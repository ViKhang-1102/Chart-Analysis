"""
Command-line interface orchestrator for Survey Analyzer using the modular components.
"""
from pathlib import Path
import os
from data_loader import read_excel_sheet, value_counts_percent, detect_column_type, is_multiselect
from chart_factory import (
    plot_single_bar_percent, plot_grouped_bar_percent, plot_stacked_bar_percent,
    plot_horizontal_bar_percent, plot_pie_percent, plot_bar_plus_line,
)
from analysis_text import export_chart_analysis_txt
import pandas as pd
# optional GUI for file selection
try:
    import tkinter as tk
    from tkinter import filedialog
except Exception:
    tk = None

PLOTS_DIR = Path('plots')
REPORTS_DIR = Path('reports')
PLOTS_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)

import re

def sanitize_filename(s: str) -> str:
    """Replace characters that are invalid in file names on most OS."""
    return re.sub(r'[\\/*?:"<>|]', '_', s)


def safe_input(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except (KeyboardInterrupt, EOFError):
        print('\nCancelled')
        return 'q'


def choose_orientation() -> str:
    print("Choose bar orientation: 1) Vertical  2) Horizontal")
    s = safe_input("Choose (1/2, Enter for Vertical): ")
    if s == '2':
        return 'horizontal'
    return 'vertical'


def run_single(df: pd.DataFrame):
    print("Select one column for single analysis:")
    for i, c in enumerate(df.columns, start=1):
        print(f"  {i}. {c}")
    s = safe_input("Choose by number or name: ")
    if s.lower() == 'q' or not s:
        return
    if s.isdigit():
        idx = int(s)-1
        col = df.columns[idx]
    else:
        col = s
    orientation = choose_orientation()
    # default to percent plots
    title = f"Distribution: {col}"
    safe_base = sanitize_filename(f"single_{col}_{orientation}")
    save_img = PLOTS_DIR / f"{safe_base}.png"
    save_txt = REPORTS_DIR / f"{safe_base}.txt"
    try:
        plot_single_bar_percent(df[col], title, orientation=orientation, save_path=save_img, show=True)
        dfp = value_counts_percent(df[col])
        export_chart_analysis_txt('Single bar (percent)', dfp, save_txt, title=title)
        print(f"Saved: {save_img} and {save_txt}")
    except Exception as e:
        print(f"Error while plotting/saving: {e}")
        return


def run_grouped(df: pd.DataFrame):
    print("Select multiple columns (comma separated by number or name):")
    for i, c in enumerate(df.columns, start=1):
        print(f"  {i}. {c}")
    s = safe_input("Choose (e.g., 1,3 or Age,Platform): ")
    if s.lower() == 'q' or not s:
        return
    parts = [p.strip() for p in s.split(',') if p.strip()]
    cols = []
    for p in parts:
        if p.isdigit():
            idx = int(p)-1
            cols.append(df.columns[idx])
        else:
            matches = [c for c in df.columns if p.lower() in c.lower()]
            if matches:
                cols.extend(matches)
    cols = list(dict.fromkeys(cols))
    if len(cols) < 2:
        print('Need at least 2 columns')
        return
    # Ask whether to process sequentially or produce a combined chart
    from data_loader import same_answer_scale, decide_orientation
    same_scale = same_answer_scale(df, cols)
    print("Processing options:")
    print("  1) Process each question separately (recommended)")
    print("  2) Attempt combined chart (only if identical answer scales)")
    mode = safe_input("Choose (1/2, Enter for 1): ")
    if not mode or mode == '1':
        # ask whether to set orientation globally or per-question
        print("Orientation: 1) Auto (recommended)  2) Vertical  3) Horizontal  4) Per-question")
        ochoice = safe_input("Choose orientation mode (Enter Auto): ")
        for c in cols:
            ser = df[c]
            # decide orientation
            if ochoice == '2':
                ori = 'vertical'
            elif ochoice == '3':
                ori = 'horizontal'
            elif ochoice == '4':
                # ask per question
                print(f"Question: {c}")
                print("  1) Auto  2) Vertical  3) Horizontal")
                sel = safe_input("Choose for this question (Enter Auto): ")
                if sel == '2':
                    ori = 'vertical'
                elif sel == '3':
                    ori = 'horizontal'
                else:
                    ori = decide_orientation(ser)
            else:
                ori = decide_orientation(ser)
            safe_base = sanitize_filename(f"single_{c}_{ori}")
            save_img = PLOTS_DIR / f"{safe_base}.png"
            save_txt = REPORTS_DIR / f"{safe_base}.txt"
            try:
                plot_single_bar_percent(ser, f"Distribution: {c}", orientation=ori, save_path=save_img, show=True)
                dfp = value_counts_percent(ser)
                export_chart_analysis_txt('Single bar (percent)', dfp, save_txt, title=f"Distribution: {c}")
                print(f"Saved: {save_img} and {save_txt}")
            except Exception as e:
                print(f"Error plotting/question {c}: {e}")
        return
    else:
        # combined chart path
        if not same_scale:
            print("Warning: Columns do not share identical answer scales. Combined chart is not recommended.")
            ok = safe_input("Proceed with combined chart anyway? (y/n): ")
            if ok.lower() != 'y':
                print("Cancelled combined chart. Processing separately instead.")
                return run_grouped(df)
        orientation = choose_orientation()
        title = ' / '.join(cols)
        series_list = [df[c] for c in cols]
        safe_base = sanitize_filename(f"grouped_{'+'.join(cols)}_{orientation}")
        save_img = PLOTS_DIR / f"{safe_base}.png"
        save_txt = REPORTS_DIR / f"{safe_base}.txt"
        # Recommend stacked if similar types
        types = [detect_column_type(df[c]) for c in cols]
        if len(set(types)) == 1:
            print('Columns have same type. Suggest stacked percent chart. You may override.')
        print('Choose chart format: 1) Grouped 2) Stacked')
        fmt = safe_input('Choose (1/2, Enter default Grouped): ')
        try:
            if fmt == '2':
                plot_stacked_bar_percent(series_list, cols, title, orientation=orientation, save_path=save_img, show=True)
                with open(save_txt, 'w', encoding='utf-8') as f:
                    f.write(f'Grouped stacked percent chart for: {title}\n')
                print(f"Saved: {save_img} and {save_txt}")
            else:
                plot_grouped_bar_percent(series_list, cols, title, orientation=orientation, save_path=save_img, show=True)
                with open(save_txt, 'w', encoding='utf-8') as f:
                    f.write(f'Grouped bar percent chart for: {title}\n')
                print(f"Saved: {save_img} and {save_txt}")
        except Exception as e:
            print(f"Error while plotting/saving grouped chart: {e}")
            return


def run_pie(df: pd.DataFrame):
    print("Select one categorical column for pie/donut:")
    for i, c in enumerate(df.columns, start=1):
        print(f"  {i}. {c}")
    s = safe_input('Choose by number or name: ')
    if s.lower() == 'q' or not s:
        return
    if s.isdigit():
        col = df.columns[int(s)-1]
    else:
        col = s
    donut = safe_input('Donut chart? (y/n): ').lower() == 'y'
    title = f'Pie: {col}'
    safe_base = sanitize_filename(f'pie_{col}')
    save_img = PLOTS_DIR / f'{safe_base}.png'
    save_txt = REPORTS_DIR / f'{safe_base}.txt'
    try:
        plot_pie_percent(df[col], title, donut=donut, save_path=save_img, show=True)
        dfp = value_counts_percent(df[col])
        export_chart_analysis_txt('Pie (percent)', dfp, save_txt, title)
        print(f"Saved: {save_img} and {save_txt}")
    except Exception as e:
        print(f"Error while plotting/saving pie chart: {e}")
        return


def choose_file_dialog():
    # Try GUI file dialog first, fallback to text input
    if tk:
        root = tk.Tk()
        root.withdraw()
        path = filedialog.askopenfilename(title='Select Excel file', filetypes=[('Excel files', '*.xlsx *.xls'), ('All files', '*.*')])
        if path:
            return path
    # fallback
    p = safe_input('Enter path to Excel file (or q to quit): ')
    return p


def main_cli():
    print('Survey Analyzer - modular CLI')
    path = choose_file_dialog()
    if not path or path.lower() == 'q':
        return
    # Allow user to select sheet if multiple sheets exist
    try:
        xls = pd.ExcelFile(path, engine='openpyxl')
        sheets = xls.sheet_names
    except Exception as e:
        print(f'Failed to read Excel file: {e}')
        return
    if len(sheets) > 1:
        print('Available sheets:')
        for i, s in enumerate(sheets, start=1):
            print(f"  {i}. {s}")
        sel = safe_input('Choose sheet by number or name (Enter for first): ')
        if not sel:
            sheet = sheets[0]
        elif sel.isdigit():
            si = int(sel)
            if 1 <= si <= len(sheets):
                sheet = sheets[si-1]
            else:
                sheet = sheets[0]
        else:
            sheet = sel if sel in sheets else sheets[0]
    else:
        sheet = sheets[0]

    sheet, df = read_excel_sheet(path, sheet)
    print(f'Loaded sheet: {sheet} with {df.shape[0]} rows and {df.shape[1]} columns')

    while True:
        print('\nMain menu:')
        print('  1) Single question (percent bar)')
        print('  2) Grouped questions (percent)')
        print('  3) Pie / Donut')
        print('  q) Quit')
        c = safe_input('Choose: ')
        if c == '1':
            run_single(df)
        elif c == '2':
            run_grouped(df)
        elif c == '3':
            run_pie(df)
        elif c.lower() == 'q':
            break
        else:
            print('Unknown option')


if __name__ == '__main__':
    main_cli()
