#!/usr/bin/env python3
"""
Survey Analyzer - interactive terminal tool for analyzing Excel survey data
Dependencies: pandas, matplotlib, seaborn, openpyxl, tkinter
"""

import os
import sys
import re
import textwrap
from pathlib import Path
from typing import List, Tuple

try:
    import pandas as pd
    import matplotlib.pyplot as plt
    import seaborn as sns
    import numpy as np
except ImportError as e:
    print("Required libraries are missing. Please install: pandas, matplotlib, seaborn, openpyxl")
    print("You can run: pip install pandas matplotlib seaborn openpyxl")
    sys.exit(1)

# Use tkinter for file selection
try:
    import tkinter as tk
    from tkinter import filedialog
except Exception:
    tk = None

# Globals
PLOTS_DIR = Path("plots")
PLOTS_DIR.mkdir(exist_ok=True)
REPORTS_DIR = Path("reports")
REPORTS_DIR.mkdir(exist_ok=True)

# ------------------------ Utility helpers ------------------------

def safe_input(prompt: str) -> str:
    """Input wrapper: allow user to cancel by entering 'q' or empty input when appropriate."""
    try:
        val = input(prompt)
    except (KeyboardInterrupt, EOFError):
        print("\nOperation cancelled by user.")
        return "q"
    return val.strip()


def clean_filename(s: str) -> str:
    """Make a safe filename from a string."""
    s = re.sub(r'[\\/*?<>|:"]+', '', s)
    s = re.sub(r"\s+", "_", s)
    return s[:200]


def print_header(title: str):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60 + "\n")


# ------------------------ File & sheet selection ------------------------

def choose_file() -> str:
    """Open a file dialog (if available) or prompt for path."""
    print("Select an Excel file (.xlsx/.xls) to analyze. Type 'q' to cancel.")
    if tk:
        root = tk.Tk()
        root.withdraw()
        path = filedialog.askopenfilename(
            title="Select Excel file",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*")],
        )
        if path:
            print(f"Selected: {path}")
            return path
    while True:
        p = safe_input("Enter path to Excel file (or 'q' to cancel): ")
        if not p or p.lower() == "q":
            return ""
        if os.path.isfile(p):
            return p
        print("File not found. Please try again.")


def choose_sheet(path: str) -> Tuple[str, pd.DataFrame]:
    """Allow user to choose sheet; default is first sheet."""
    try:
        xls = pd.ExcelFile(path, engine="openpyxl")
        sheets = xls.sheet_names
    except Exception as e:
        raise RuntimeError(f"Failed reading Excel file: {e}")

    print("Available sheets:")
    for idx, s in enumerate(sheets, start=1):
        print(f"  {idx}. {s}")
    sel = safe_input("Choose sheet by number or name (Enter for first sheet): ")
    if not sel:
        sheet = sheets[0]
    else:
        if sel.isdigit():
            i = int(sel)
            if 1 <= i <= len(sheets):
                sheet = sheets[i - 1]
            else:
                print("Invalid number, defaulting to first sheet.")
                sheet = sheets[0]
        else:
            if sel in sheets:
                sheet = sel
            else:
                print("Name not found, defaulting to first sheet.")
                sheet = sheets[0]
    df = pd.read_excel(path, sheet_name=sheet, engine="openpyxl")
    return sheet, df


# ------------------------ Data inspection ------------------------

def detect_column_type(series: pd.Series) -> str:
    """Return 'numeric', 'categorical', or 'text'"""
    if pd.api.types.is_numeric_dtype(series.dropna()):
        return "numeric"
    # treat booleans as categorical
    if pd.api.types.is_bool_dtype(series.dropna()):
        return "categorical"
    # object dtype: examine uniques and lengths
    s = series.dropna().astype(str)
    n = len(s)
    uniques = s.unique()
    nunique = len(uniques)
    avg_len = s.map(len).mean() if n > 0 else 0
    # heuristics
    if nunique <= 20:
        return "categorical"
    if avg_len > 80 or nunique / max(1, n) > 0.7:
        return "text"
    return "categorical"


def inspect_dataframe(df: pd.DataFrame):
    print_header("Data Overview")
    print(f"Rows: {df.shape[0]}, Columns: {df.shape[1]}")
    print("Columns:")
    for i, col in enumerate(df.columns, start=1):
        ser = df[col]
        col_type = detect_column_type(ser)
        na = ser.isna().sum()
        na_pct = na / max(1, len(df))
        note = []
        if na == len(df):
            note.append("EMPTY")
        elif na_pct > 0.5:
            note.append(f"{na_pct:.0%} missing")
        print(f"  {i:3}. {col}  [{col_type}]  -- Missing: {na} ({na_pct:.0%}) {' '.join(note)}")


# ------------------------ Column selection ------------------------

def parse_selection(selection: str, df: pd.DataFrame) -> List[str]:
    """Parse user selection like '1,3,5', '2-6', or substrings 'age,platform' and return column names."""
    cols = []
    selection = selection.strip()
    if not selection:
        return cols
    parts = [p.strip() for p in selection.split(",") if p.strip()]
    for p in parts:
        # range
        if re.match(r"^\d+\s*-\s*\d+$", p):
            a, b = [int(x) for x in re.split(r"-", p)]
            for i in range(min(a, b), max(a, b) + 1):
                if 1 <= i <= len(df.columns):
                    cols.append(df.columns[i - 1])
        elif p.isdigit():
            i = int(p)
            if 1 <= i <= len(df.columns):
                cols.append(df.columns[i - 1])
        else:
            # treat as partial name, case-insensitive
            pat = p.lower()
            matched = [c for c in df.columns if pat in c.lower()]
            if matched:
                cols.extend(matched)
            else:
                print(f"No column matching '{p}'")
    # unique and preserve order
    seen = set()
    out = []
    for c in cols:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def choose_columns(df: pd.DataFrame, multi: bool = True) -> List[str]:
    print_header("Choose columns to analyze")
    for i, col in enumerate(df.columns, start=1):
        print(f"  {i:3}. {col}")
    while True:
        s = safe_input("Select columns (e.g., '1,3,5' or '2-6' or 'age,platform'). 'q' to cancel: ")
        if not s or s.lower() == "q":
            return []
        cols = parse_selection(s, df)
        if not cols:
            print("No columns selected. Try again.")
            continue
        if not multi and len(cols) > 1:
            print("Please select only one column for this operation.")
            continue
        print("Selected columns:")
        for c in cols:
            print(f" - {c}")
        ok = safe_input("Proceed with these columns? (y/n): ")
        if ok.lower() == 'y':
            return cols


# ------------------------ Multi-select handling ------------------------

def is_multiselect(series: pd.Series) -> bool:
    """Detect if column contains multi-select answers separated by , ; or |"""
    if series.dropna().empty:
        return False
    sample = series.dropna().astype(str).sample(min(30, len(series.dropna())))
    sep_pattern = re.compile(r"[,;|]")
    count = sample.map(lambda x: bool(sep_pattern.search(x))).sum()
    return count >= 1


def explode_multiselect(series: pd.Series) -> pd.Series:
    """Return a Series of individual choices (flattened)"""
    parts = series.dropna().astype(str).map(lambda s: re.split(r"[,;|]", s))
    all_items = []
    for row_items in parts:
        for it in row_items:
            v = it.strip()
            if v:
                all_items.append(v)
    return pd.Series(all_items)


# ------------------------ Frequency and crosstab helpers ------------------------

def value_counts_for_column(series: pd.Series, normalize=False) -> pd.DataFrame:
    if is_multiselect(series):
        exploded = explode_multiselect(series)
        vc = exploded.value_counts(normalize=normalize)
    else:
        vc = series.fillna("(Missing)").astype(str).value_counts(normalize=normalize)
    df = vc.rename_axis('value').reset_index(name='count' if not normalize else 'proportion')
    if normalize:
        df['percent'] = df.iloc[:, 1] * 100
    return df


# ------------------------ Plotting ------------------------

def ensure_plot_style():
    sns.set(style='whitegrid')


def is_ordinal(series: pd.Series) -> bool:
    """Heuristic: small discrete numeric range or common Likert items."""
    if series.dropna().empty:
        return False
    s = series.dropna().astype(str)
    uniques = set([v.strip().lower() for v in s.unique()])
    likert_samples = {
        'strongly agree', 'agree', 'neutral', 'disagree', 'strongly disagree',
        'very often', 'often', 'sometimes', 'rarely', 'never'
    }
    if uniques & likert_samples:
        return True
    if pd.api.types.is_numeric_dtype(s) or all(re.match(r"^-?\d+(\.\d+)?$", x) for x in uniques):
        if 2 <= len(uniques) <= 7:
            return True
    return False


def annotate_bar_values(ax, total=None, show_percent=True):
    """Annotate bars with percent or counts."""
    for p in ax.patches:
        try:
            width = p.get_width()
            height = p.get_height()
            if width == 0 and height == 0:
                continue
            # horizontal bars (seaborn barplot with x=count, y=category)
            if p.get_x() < p.get_y():
                # not reliable; handle general case by orientation
                pass
        except Exception:
            pass
    # Simpler general annotation: use axis patches
    total_val = total
    for patch in ax.patches:
        x = patch.get_x()
        y = patch.get_y()
        w = patch.get_width()
        h = patch.get_height()
        # If horizontal bar (width > height): annotate at end of bar
        if w >= h:
            val = w
            if total_val and show_percent:
                txt = f"{val:.0f} ({val/total_val*100:.1f}%)"
            else:
                txt = f"{val:.0f}"
            ax.text(x + w + max(0.01 * total_val if total_val else 1, 0.1), y + h/2, txt, va='center')
        else:
            # vertical bars
            val = h
            if total_val and show_percent:
                txt = f"{val:.0f}\n({val/total_val*100:.1f}%)"
            else:
                txt = f"{val:.0f}"
            ax.text(x + w/2, y + h + 0.01 * (total_val if total_val else 1), txt, ha='center')


def generate_text_report(title: str, counts_df: pd.DataFrame, filename: Path, analysis_type: str = 'Univariate', group_context: dict = None):
    """Create a short academic-level (B1-B2) text report summarizing key facts."""
    lines = []
    lines.append(f"Title: {title}")
    lines.append(f"Analysis type: {analysis_type}")
    lines.append("")
    # counts_df expected to have columns 'value', 'count' and optionally 'percent'
    lines.append("Main statistics:")
    if 'percent' in counts_df.columns:
        for _, row in counts_df.sort_values(by='count', ascending=False).head(10).iterrows():
            lines.append(f" - {row['value']}: {int(row['count'])} ({row.get('percent'):.1f}%)")
    else:
        for _, row in counts_df.sort_values(by='count', ascending=False).head(10).iterrows():
            lines.append(f" - {row['value']}: {int(row['count'])}")
    lines.append("")

    # Simple observations
    top = counts_df.sort_values(by='count', ascending=False).head(3)
    if len(top) >= 1:
        lines.append("Key observations:")
        t0 = top.iloc[0]
        lines.append(f" - The most frequent response is '{t0['value']}' with {int(t0['count'])} responses ({t0.get('percent', (t0['count']/counts_df['count'].sum())*100):.1f}%).")
        if len(top) >= 2:
            t1 = top.iloc[1]
            lines.append(f" - The second most common is '{t1['value']}' with {int(t1['count'])} responses.")
    # If group_context provided, add comparative notes
    if group_context:
        lines.append("")
        lines.append("Group comparison notes:")
        for k, df in group_context.items():
            lines.append(f" - Group {k}: top category {df.sort_values(by='count', ascending=False).index[0]}")
    lines.append("")
    lines.append("Short conclusion:")
    lines.append(" - The chart shows main distribution and highlights the largest categories. Interpret with caution for low-frequency categories and missing data.")
    lines.append(" - For further analysis, consider cross-tabulation with demographic variables to see behavior patterns.")

    filename = Path(filename)
    with open(filename, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print(f"Saved text report: {filename}")


def plot_single_column(df: pd.DataFrame, col: str, plot_type: str, save: bool = True):
    ser = df[col]
    coltype = detect_column_type(ser)
    title = f"{col}"
    ensure_plot_style()
    fig, ax = plt.subplots(figsize=(8, 6))

    if plot_type == 'pie':
        if coltype == 'numeric':
            print(f"Pie chart not valid for numeric column '{col}'.")
            plt.close(fig)
            return None
        vc = value_counts_for_column(ser, normalize=True).set_index('value')
        vc['proportion'].plot(kind='pie', autopct='%1.1f%%', ax=ax)
        ax.set_ylabel('')
        ax.set_title(title)
        # prepare counts df for report
        counts_df = value_counts_for_column(ser, normalize=False)
        counts_df['percent'] = (counts_df['count'] / counts_df['count'].sum()) * 100
    elif plot_type == 'bar':
        vc = value_counts_for_column(ser, normalize=False)
        total = vc['count'].sum()
        sns.barplot(x='count', y='value', data=vc, ax=ax)
        ax.set_title(title)
        annotate_bar_values(ax, total=total, show_percent=True)
        counts_df = vc.copy()
        counts_df['percent'] = (counts_df['count'] / total) * 100
    elif plot_type == 'line':
        if coltype != 'numeric':
            print(f"Line chart requires numeric data for column '{col}'.")
            plt.close(fig)
            return None
        ser_num = pd.to_numeric(ser.dropna(), errors='coerce')
        ser_num.plot(kind='line', ax=ax)
        ax.set_title(title)
        counts_df = pd.DataFrame({'value': ['series'], 'count': [len(ser_num)], 'percent': [100.0]})
    else:
        print(f"Unsupported plot type: {plot_type}")
        plt.close(fig)
        return None

    plt.tight_layout()
    filename = PLOTS_DIR / clean_filename(f"single_{col}_{plot_type}.png")
    if save:
        fig.savefig(filename)
        print(f"Saved plot: {filename}")
        # save report
        report_file = REPORTS_DIR / clean_filename(f"report_{col}_{plot_type}.txt")
        generate_text_report(title, counts_df, report_file, analysis_type='Univariate')
    plt.close(fig)
    return filename


def columns_related(df: pd.DataFrame, cols: List[str]) -> Tuple[bool, str]:
    """Heuristic check for relatedness and compatibility for aggregation.
    Returns (can_aggregate, reason)
    """
    types = [detect_column_type(df[c]) for c in cols]
    ordinals = [is_ordinal(df[c]) for c in cols]
    # require categorical or ordinal for aggregation
    if not all(t in ('categorical', 'numeric') or is_ordinal(df[c]) for t, c in zip(types, cols)):
        return False, "Not all columns are categorical/ordinal. Aggregation not recommended."
    # token overlap similarity
    def tokens(s):
        return set([w for w in re.split(r"\W+", s.lower()) if w])
    sims = []
    for i in range(len(cols)):
        for j in range(i+1, len(cols)):
            t1 = tokens(cols[i])
            t2 = tokens(cols[j])
            inter = t1 & t2
            union = t1 | t2
            sim = len(inter) / len(union) if union else 0
            sims.append(sim)
    avg_sim = sum(sims)/len(sims) if sims else 0
    if avg_sim >= 0.2:
        return True, f"Column names share tokens (avg similarity {avg_sim:.2f}), suggest aggregation."
    # check common demographic keywords
    demo_keywords = {'age','gender','occupation','income','education','group','segment'}
    for c in cols:
        if demo_keywords & tokens(c):
            return True, "Demographic keywords found, aggregation may be meaningful."
    return False, "No strong token similarity or demographic keywords found; prefer side-by-side comparison."


def plot_grouped_questions(df: pd.DataFrame, cols: List[str], plot_kind: str = 'grouped', save: bool = True):
    # For each column get counts (non-normalized) for consistent categories
    series_list = []
    all_categories = set()
    for c in cols:
        ser = df[c]
        if is_multiselect(ser):
            exploded = explode_multiselect(ser)
            vc = exploded.value_counts()
        else:
            vc = ser.fillna('(Missing)').astype(str).value_counts()
        vc.name = c
        series_list.append(vc)
        all_categories.update(vc.index.tolist())
    cats = sorted(all_categories)
    mat = pd.DataFrame(index=cats)
    for s in series_list:
        mat[s.name] = s.reindex(cats).fillna(0).astype(int)
    ensure_plot_style()
    fig, ax = plt.subplots(figsize=(10, 6))
    if plot_kind == 'stacked':
        # normalize to percent for stacked percentage view
        mat_pct = mat.div(mat.sum(axis=0).replace(0,1), axis=1) * 100
        mat_pct.plot(kind='bar', stacked=True, ax=ax)
        ax.set_ylabel('Percent')
        annotate_bar_values(ax, total=100, show_percent=True)
    else:
        # For grouped (parallel) charts, show percent by default rather than raw counts
        mat_pct = mat.div(mat.sum(axis=0).replace(0,1), axis=1) * 100
        mat_pct.plot(kind='bar', stacked=False, ax=ax)
        ax.set_ylabel('Percent')
        # Annotate each bar with percent and corresponding raw count
        # iterate columns and positions to place annotations
        for col_idx, col in enumerate(mat_pct.columns):
            pct_series = mat_pct[col]
            count_series = mat[col]
            for idx, pct in enumerate(pct_series):
                if pct <= 0:
                    continue
                # x position: idx + offset for grouped bars
                # compute bar center offset similar to pandas plotting internals
                ncols = len(mat_pct.columns)
                total_width = 0.8
                width = total_width / ncols
                # positions are idx + (col_idx - ncols/2)*width + width/2
                xpos = idx + (col_idx - (ncols-1)/2) * width
                # place text slightly above the bar
                ax.text(xpos, pct + 0.5, f"{pct:.1f}%\n(n={int(count_series.iloc[idx])})", ha='center', va='bottom', fontsize=8)
    ax.set_title(' / '.join(cols))
    plt.tight_layout()
    filename = PLOTS_DIR / clean_filename(f"group_{'+'.join(cols)}_{plot_kind}.png")
    if save:
        fig.savefig(filename)
        print(f"Saved plot: {filename}")
        # summary report
        combined = mat.fillna(0).astype(int)
        report_file = REPORTS_DIR / clean_filename(f"report_group_{'+'.join(cols)}_{plot_kind}.txt")
        # create a simple summary DataFrame
        summary = combined.sum(axis=1).reset_index()
        summary.columns = ['value','count']
        summary['percent'] = (summary['count'] / summary['count'].sum()) * 100
        generate_text_report(' / '.join(cols), summary, report_file, analysis_type=('Aggregated' if plot_kind!='grouped' else 'Grouped'))
    plt.close(fig)
    return filename


def plot_side_by_side_subplots(df: pd.DataFrame, cols: List[str], cols_per_row: int = 2, save: bool = True):
    n = len(cols)
    rows = (n + cols_per_row - 1)//cols_per_row
    ensure_plot_style()
    fig, axes = plt.subplots(rows, cols_per_row, figsize=(8*cols_per_row, 4*rows))
    axes = axes.flatten() if hasattr(axes, 'flatten') else [axes]
    combined_summary = []
    for ax, c in zip(axes, cols):
        ser = df[c]
        vc = value_counts_for_column(ser, normalize=False)
        total = vc['count'].sum()
        sns.barplot(x='count', y='value', data=vc, ax=ax)
        ax.set_title(c)
        annotate_bar_values(ax, total=total, show_percent=True)
        vc['percent'] = (vc['count'] / total) * 100
        combined_summary.append((c, vc))
    # hide extra axes
    for ax in axes[len(cols):]:
        fig.delaxes(ax)
    plt.tight_layout()
    filename = PLOTS_DIR / clean_filename(f"subplots_{'+'.join(cols)}.png")
    if save:
        fig.savefig(filename)
        print(f"Saved plot: {filename}")
        # aggregate summary for report
        # Create a brief combined report
        rpt_file = REPORTS_DIR / clean_filename(f"report_subplots_{'+'.join(cols)}.txt")
        lines = [f"Side-by-side comparison: {' / '.join(cols)}", '']
        for c, vc in combined_summary:
            top = vc.sort_values(by='count', ascending=False).iloc[0]
            lines.append(f" - {c}: top response '{top['value']}' ({int(top['count'])} responses, {top['percent']:.1f}%)")
        with open(rpt_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        print(f"Saved text report: {rpt_file}")
    plt.close(fig)
    return filename


def plot_compare_by_group(df: pd.DataFrame, group_col: str, compare_cols: List[str], plot_kind: str = 'grouped', normalize: bool = True, save: bool = True):
    # Build crosstabs for each compare_col and combine
    combined = None
    for c in compare_cols:
        ser = df[c]
        if is_multiselect(ser):
            exploded = df[[group_col, c]].dropna()
            exploded = exploded.assign(**{c: exploded[c].astype(str).str.split(r"[,;|]")})
            exploded = exploded.explode(c)
            ct = pd.crosstab(exploded[group_col].astype(str), exploded[c].astype(str))
        else:
            ct = pd.crosstab(df[group_col].astype(str), df[c].fillna('(Missing)').astype(str))
        if normalize:
            ct = ct.div(ct.sum(axis=1), axis=0) * 100
        # prefix columns to avoid clashes
        ct.columns = [f"{c}::{col}" for col in ct.columns]
        if combined is None:
            combined = ct
        else:
            combined = combined.join(ct, how='outer').fillna(0)
    if combined is None:
        print("No data to compare.")
        return None
    ensure_plot_style()
    fig, ax = plt.subplots(figsize=(12, 6))
    if plot_kind == 'stacked':
        combined.plot(kind='bar', stacked=True, ax=ax)
    else:
        combined.plot(kind='bar', stacked=False, ax=ax)
    ax.set_ylabel('Percent' if normalize else 'Count')
    ax.set_title(f"Compare by {group_col}: " + ",".join(compare_cols))
    plt.tight_layout()
    filename = PLOTS_DIR / clean_filename(f"compare_{group_col}_{'+'.join(compare_cols)}_{plot_kind}.png")
    if save:
        fig.savefig(filename)
        print(f"Saved plot: {filename}")
    plt.close(fig)
    return filename


# ------------------------ Export helpers ------------------------

def offer_export_df(df: pd.DataFrame, default_name: str):
    s = safe_input("Export data table to CSV? (y/n): ")
    if s.lower() == 'y':
        fname = safe_input(f"Enter filename (default: {default_name}): ")
        if not fname:
            fname = default_name
        path = Path(fname)
        if not path.suffix:
            path = path.with_suffix('.csv')
        df.to_csv(path, index=True)
        print(f"Saved CSV: {path}")


# ------------------------ Interactive flows ------------------------

def mode_single(df: pd.DataFrame):
    cols = choose_columns(df, multi=True)
    if not cols:
        return
    print("Choose plot type for single-column analyses:")
    print("  1. Bar chart")
    print("  2. Pie chart (only categorical)")
    print("  3. Line chart (only numeric)")
    sel = safe_input("Choose (1/2/3): ")
    map_sel = {'1': 'bar', '2': 'pie', '3': 'line'}
    plot_type = map_sel.get(sel, 'bar')
    for c in cols:
        filename = plot_single_column(df, c, plot_type)
        if filename is not None:
            # also offer frequency export
            vc = value_counts_for_column(df[c], normalize=False)
            offer_export_df(vc, clean_filename(f"freq_{c}.csv"))


def mode_group(df: pd.DataFrame):
    cols = choose_columns(df, multi=True)
    if not cols or len(cols) < 2:
        print("Please select at least two columns for group analysis.")
        return
    can_agg, reason = columns_related(df, cols)
    print_header("Group analysis - decision support")
    print(f"Heuristic: {reason}")
    print("Choose how to present these questions:")
    print("  1. Side-by-side subplots (recommended when variables are different)")
    print("  2. Grouped bar chart (parallel comparison)")
    print("  3. Stacked bar chart (aggregate % stacked)")
    choice = safe_input("Choose (1/2/3). Enter to accept recommendation: ")
    if not choice:
        # choose recommended
        if can_agg:
            chosen = '3'  # stacked by default when aggregation allowed
        else:
            chosen = '1'
    else:
        chosen = choice
    if chosen == '1':
        print("Creating side-by-side subplots (no aggregation).")
        plot_side_by_side_subplots(df, cols)
    elif chosen == '2':
        print("Creating grouped bar chart (parallel groups). Ensure you interpret as side-by-side comparison, not aggregated counts.")
        plot_grouped_questions(df, cols, plot_kind='grouped')
    elif chosen == '3':
        if not can_agg:
            print("Warning: aggregation not recommended for these columns. Confirm to proceed.")
            ok = safe_input("Proceed with stacked aggregation? (y/n): ")
            if ok.lower() != 'y':
                print("Cancelled aggregation. Creating side-by-side subplots instead.")
                plot_side_by_side_subplots(df, cols)
                return
        print("Creating stacked bar chart (percent stacked).")
        plot_grouped_questions(df, cols, plot_kind='stacked')
    else:
        print("Unknown choice, aborting.")
        return
    # offer to export combined frequency
    combined = None
    for c in cols:
        vc = value_counts_for_column(df[c], normalize=False).set_index('value')['count']
        vc.name = c
        if combined is None:
            combined = vc
        else:
            combined = pd.concat([combined, vc], axis=1)
    if combined is not None:
        combined = combined.fillna(0).astype(int)
        offer_export_df(combined, clean_filename(f"group_freq_{'+'.join(cols)}.csv"))


def smart_analysis(df: pd.DataFrame):
    print_header("Smart analysis - recommendation engine")
    print("Select one or more columns for smart analysis:")
    cols = choose_columns(df, multi=True)
    if not cols:
        return
    if len(cols) == 1:
        c = cols[0]
        print(f"Single column detected: {c} -> running univariate analysis.")
        print("Choose plot type (1:Bar, 2:Pie, 3:Line). Enter for default (Bar).")
        sel = safe_input("Choose (1/2/3): ")
        map_sel = {'1': 'bar', '2': 'pie', '3': 'line'}
        plot_type = map_sel.get(sel, 'bar')
        plot_single_column(df, c, plot_type)
        return
    # multiple columns: decide whether to aggregate
    can_agg, reason = columns_related(df, cols)
    print(f"Recommendation: {reason}")
    print("Options:")
    print("  1. Perform aggregated analysis (if recommended)")
    print("  2. Do side-by-side comparison (subplots)")
    print("  3. Do pairwise crosstabs across selected columns")
    choice = safe_input("Choose (1/2/3) or 'q' to cancel. Enter to accept recommendation: ")
    if not choice:
        if can_agg:
            choice = '1'
        else:
            choice = '2'
    if choice == '1':
        if not can_agg:
            ok = safe_input("Aggregation not recommended. Proceed anyway? (y/n): ")
            if ok.lower() != 'y':
                print("Cancelled. Defaulting to side-by-side.")
                plot_side_by_side_subplots(df, cols)
                return
        print("Running aggregated stacked percent chart.")
        plot_grouped_questions(df, cols, plot_kind='stacked')
    elif choice == '2':
        print("Creating side-by-side subplots (no aggregation).")
        plot_side_by_side_subplots(df, cols)
    elif choice == '3':
        print("Generating pairwise crosstabs (this may create multiple CSV/text outputs).")
        for i in range(len(cols)):
            for j in range(i+1, len(cols)):
                a, b = cols[i], cols[j]
                print(f"Crosstab: {a} x {b}")
                if is_multiselect(df[a]) or is_multiselect(df[b]):
                    # for simplicity, explode both sides
                    da = df[[a,b]].dropna()
                    da = da.assign(**{a: da[a].astype(str).str.split(r"[,;|]"), b: da[b].astype(str).str.split(r"[,;|]")})
                    da = da.explode(a).explode(b)
                    ct = pd.crosstab(da[a].astype(str), da[b].astype(str))
                else:
                    ct = pd.crosstab(df[a].fillna('(Missing)').astype(str), df[b].fillna('(Missing)').astype(str))
                pct = ct.div(ct.sum(axis=1), axis=0) * 100
                offer_export_df(ct, clean_filename(f"crosstab_{a}_{b}.csv"))
                offer_export_df(pct, clean_filename(f"crosstab_pct_{a}_{b}.csv"))
                rpt = REPORTS_DIR / clean_filename(f"report_crosstab_{a}_{b}.txt")
                lines = [f"Crosstab: {a} x {b}", ""]
                for idx in ct.index:
                    top = ct.loc[idx].sort_values(ascending=False).head(3)
                    lines.append(f" - {idx}: top ->")
                    for kk, vv in top.items():
                        lines.append(f"    - {kk}: {vv} ({pct.loc[idx, kk]:.1f}%)")
                with open(rpt, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(lines))
                print(f"Saved text report: {rpt}")
    else:
        print("Cancelled or unknown option.")


def mode_compare(df: pd.DataFrame):
    print_header("Comparison by group")
    print("Select the grouping (categorical) column:")
    group_cols = choose_columns(df, multi=False)
    if not group_cols:
        return
    group_col = group_cols[0]
    print(f"Group by: {group_col}")
    print("Select one or more columns to compare (these will be shown per group):")
    comp_cols = choose_columns(df, multi=True)
    if not comp_cols:
        return
    print("Choose chart style:")
    print("  1. Grouped")
    print("  2. Stacked")
    sel = safe_input("Choose (1/2): ")
    kind = 'stacked' if sel == '2' else 'grouped'
    filename = plot_compare_by_group(df, group_col, comp_cols, plot_kind=kind, normalize=True)
    # offer export crosstabs
    for c in comp_cols:
        if is_multiselect(df[c]):
            exploded = df[[group_col, c]].dropna()
            exploded = exploded.assign(**{c: exploded[c].astype(str).str.split(r"[,;|]")})
            exploded = exploded.explode(c)
            ct = pd.crosstab(exploded[group_col].astype(str), exploded[c].astype(str))
        else:
            ct = pd.crosstab(df[group_col].astype(str), df[c].fillna('(Missing)').astype(str))
        pct = ct.div(ct.sum(axis=1), axis=0) * 100
        offer_export_df(ct, clean_filename(f"crosstab_{group_col}_{c}.csv"))
        offer_export_df(pct, clean_filename(f"crosstab_pct_{group_col}_{c}.csv"))
        # save a short text report summarizing top categories per group
        rpt = REPORTS_DIR / clean_filename(f"report_crosstab_{group_col}_{c}.txt")
        lines = [f"Crosstab: {group_col} x {c}", ""]
        for grp in ct.index:
            top = ct.loc[grp].sort_values(ascending=False).head(3)
            lines.append(f" - Group {grp}: top categories:")
            for idx, val in top.items():
                lines.append(f"    - {idx}: {val} ({pct.loc[grp, idx]:.1f}%)")
        with open(rpt, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        print(f"Saved text report: {rpt}")


# ------------------------ Main loop ------------------------

def main():
    print_header("Survey Analyzer - Interactive Terminal Tool")
    while True:
        path = choose_file()
        if not path:
            print("No file selected. Exiting.")
            return
        try:
            sheet, df = choose_sheet(path)
        except Exception as e:
            print(f"Error loading file: {e}")
            cont = safe_input("Try another file? (y/n): ")
            if cont.lower() != 'y':
                return
            else:
                continue
        inspect_dataframe(df)

        while True:
            print_header("Main Menu - Choose operation")
            print("  1. Single-question analysis")
            print("  2. Group analysis (multiple questions)")
            print("  3. Compare by group")
            print("  4. Smart analysis (recommendation engine)")
            print("  5. Show data head")
            print("  6. Choose another sheet/file")
            print("  q. Quit")
            choice = safe_input("Choose an option: ")
            if not choice:
                continue
            if choice == '1':
                mode_single(df)
            elif choice == '2':
                mode_group(df)
            elif choice == '3':
                mode_compare(df)
            elif choice == '4':
                smart_analysis(df)
            elif choice == '5':
                print_header("Data preview")
                print(df.head().to_string())
            elif choice == '6':
                break  # break to outer loop to choose new file/sheet
            elif choice.lower() == 'q':
                print("Goodbye.")
                return
            else:
                print("Unknown option. Try again.")


if __name__ == '__main__':
    # New modular CLI
    try:
        from cli_interface import main_cli
        main_cli()
    except Exception:
        main()
