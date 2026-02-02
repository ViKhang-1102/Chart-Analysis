import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from Survey import plot_grouped_questions
import pandas as pd
from pathlib import Path

def test_grouped_percent_output(tmp_path):
    s1 = pd.Series(['18-24']*29 + ['25-34']*1)
    s2 = pd.Series(['Shopee/Lazada']*28 + ['Brand Websites']*3 + ['Social Media']*2 + ['TikTok Shop']*21)
    s3 = pd.Series(['3']*6 + ['4']*12 + ['5']*12)
    df = pd.DataFrame({'A': s1, 'B': s2, 'C': s3})
    out = plot_grouped_questions(df, ['A','B','C'], plot_kind='grouped', save=True)
    assert Path(out).exists(), "Plot file not saved"
    # Report file should exist
    rpt = Path('reports') / f"report_group_{'+'.join(['A','B','C'])}_grouped.txt"
    assert rpt.exists(), "Report file not found"
    text = rpt.read_text(encoding='utf-8')
    assert '%' in text, "Report does not contain percent values"

if __name__ == '__main__':
    test_grouped_percent_output(None)
    print('ok')
