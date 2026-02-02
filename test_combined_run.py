import pandas as pd
from chart_factory import plot_grouped_bar_percent
s1 = pd.Series(['18-24']*29 + ['25-34']*1)
s2 = pd.Series(['Shopee/Lazada']*28 + ['Brand Websites']*3 + ['Social Media']*2 + ['TikTok Shop']*21)
s3 = pd.Series(['3']*6 + ['4']*12 + ['5']*12)
plot_grouped_bar_percent([s1,s2,s3], ['1. Age Group:','2. Frequently used online shopping platforms:','3. Rate your level of tech-savviness:'], 'Test combined', orientation='vertical', save_path='plots/test_combined_percent.png', show=False)
print('Done')
