"""
Generate textual analysis for charts. Produces .txt files suitable for academic reports (B1-B2 level).
"""
from pathlib import Path
import pandas as pd


def export_chart_analysis_txt(chart_type: str, df_percent: pd.DataFrame, file_path: Path, title: str = None):
    """Write an analytic text file including counts, percent, top/bottom and short interpretation.
    df_percent should contain columns: value, percent, count
    """
    lines = []
    if title:
        lines.append(f"Chart: {title}")
    lines.append(f"Chart type: {chart_type}")
    lines.append("")
    lines.append("Data table (value | percent | count):")
    if 'count' in df_percent.columns:
        lines.append(df_percent[['value', 'percent', 'count']].to_string(index=False))
    else:
        lines.append(df_percent[['value', 'percent']].to_string(index=False))
    lines.append("")

    if df_percent.empty:
        lines.append("No data available.")
    else:
        top = df_percent.sort_values(by='percent', ascending=False).iloc[0]
        bottom = df_percent.sort_values(by='percent', ascending=True).iloc[0]
        lines.append(f"Most selected option: {top['value']} ({top['percent']:.1f}% , n={int(top.get('count',0))})")
        lines.append("")
        # Notable trends
        # second top
        if len(df_percent) > 1:
            second = df_percent.sort_values(by='percent', ascending=False).iloc[1]
            diff = top['percent'] - second['percent']
            if top['percent'] >= 50:
                lines.append(f"Notable trend: A majority selected '{top['value']}', which may indicate a dominant preference.")
            elif diff >= 20:
                lines.append(f"Notable contrast: '{top['value']}' exceeds the next option ('{second['value']}') by {diff:.1f} percentage points.")
            else:
                lines.append("Notable trend: Responses are relatively distributed; no clear majority.")
        else:
            lines.append("Only one category present.")
        lines.append("")
        # Academic interpretation (2-3 short sentences)
        lines.append("Interpretation:")
        lines.append(f" - The distribution suggests that '{top['value']}' is the most prominent response for this question.")
        lines.append(" - Consider sample size and missing data when generalizing these results; cross-tabulate with demographic variables for deeper analysis.")

    Path(file_path).parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    return file_path
