from Survey import plot_grouped_questions
import pandas as pd
s1 = pd.Series(['18-24']*29 + ['25-34']*1)
s2 = pd.Series(['Shopee/Lazada']*28 + ['Brand Websites']*3 + ['Social Media']*2 + ['TikTok Shop']*21)
s3 = pd.Series(['3']*6 + ['4']*12 + ['5']*12)
fn = plot_grouped_questions(pd.DataFrame({'A':s1,'B':s2,'C':s3}), ['A','B','C'], plot_kind='grouped', save=True)
print('Saved to', fn)
