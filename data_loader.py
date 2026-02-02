"""
Data loader and basic data utilities for Survey Analyzer
"""
from pathlib import Path
import re
import pandas as pd
from typing import Tuple, List


def detect_column_type(series: pd.Series) -> str:
    if pd.api.types.is_numeric_dtype(series.dropna()):
        return "numeric"
    if pd.api.types.is_bool_dtype(series.dropna()):
        return "categorical"
    s = series.dropna().astype(str)
    n = len(s)
    uniques = s.unique()
    nunique = len(uniques)
    avg_len = s.map(len).mean() if n > 0 else 0
    if nunique <= 20:
        return "categorical"
    if avg_len > 80 or nunique / max(1, n) > 0.7:
        return "text"
    return "categorical"


def is_multiselect(series: pd.Series) -> bool:
    """Detect if column contains multi-select answers separated by comma/semicolon/pipe.
    Uses both token detection and proportion threshold to avoid false positives.
    """
    if series.dropna().empty:
        return False
    s = series.dropna().astype(str)
    sep_pattern = re.compile(r"[,;|]")
    # proportion of rows containing separators
    prop = s.map(lambda x: bool(sep_pattern.search(x))).mean()
    # also check if typical number of options per cell > 1
    sample = s.sample(min(100, len(s)))
    avg_parts = sample.map(lambda x: len([p for p in re.split(r"[,;|]", x) if p.strip()])).mean()
    return prop >= 0.05 or avg_parts > 1.5


def explode_multiselect(series: pd.Series) -> pd.Series:
    """Return flattened Series of individual choices split by comma/semicolon/pipe and trimmed."""
    parts = series.dropna().astype(str).map(lambda s: re.split(r"[,;|]", s))
    all_items = []
    for row_items in parts:
        for it in row_items:
            v = it.strip()
            if v:
                all_items.append(v)
    return pd.Series(all_items)


def value_counts_percent(series: pd.Series) -> pd.DataFrame:
    """Return a DataFrame with value, percent, count"""
    if is_multiselect(series):
        exploded = explode_multiselect(series)
        vc = exploded.value_counts(normalize=True) * 100
        counts = exploded.value_counts()
    else:
        vc = series.fillna('(Missing)').astype(str).value_counts(normalize=True) * 100
        counts = series.fillna('(Missing)').astype(str).value_counts()
    df = vc.rename_axis('value').reset_index(name='percent')
    df['count'] = df['value'].map(counts.to_dict()).fillna(0).astype(int)
    return df.sort_values(by='percent', ascending=False).reset_index(drop=True)


def read_excel_sheet(path: str, sheet=None) -> Tuple[str, pd.DataFrame]:
    xls = pd.ExcelFile(path, engine='openpyxl')
    sheets = xls.sheet_names
    if sheet is None:
        sheet = sheets[0]
    df = pd.read_excel(path, sheet_name=sheet, engine='openpyxl')


def same_answer_scale(df: pd.DataFrame, cols: List[str]) -> bool:
    """Check if all columns share identical set of answer options (after explode and trimming)."""
    sets = []
    for c in cols:
        ser = df[c].dropna().astype(str)
        if is_multiselect(ser):
            vals = set(explode_multiselect(ser).astype(str).str.strip().unique())
        else:
            vals = set(ser.str.strip().unique())
        sets.append(vals)
    if not sets:
        return False
    first = sets[0]
    return all(s == first for s in sets)


def decide_orientation(series: pd.Series) -> str:
    """Heuristic to decide chart orientation: horizontal for long labels or multiselects."""
    if is_multiselect(series):
        return 'horizontal'
    s = series.dropna().astype(str)
    if s.empty:
        return 'vertical'
    avg_len = s.map(len).mean()
    unique_cnt = s.nunique()
    if avg_len > 15 or unique_cnt > 25:
        return 'horizontal'
    return 'vertical'

