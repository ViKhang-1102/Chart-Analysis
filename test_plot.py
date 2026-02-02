from chart_factory import plot_stacked_bar_percent
import pandas as pd
s1 = pd.Series(['A','B','A','C','B','A'])
s2 = pd.Series(['X','Y','X','X','Y','Z'])
print('Calling plot_stacked_bar_percent with horizontal orientation...')
plot_stacked_bar_percent([s1,s2], ['Q1','Q2'], title='Test Horizontal Stacked', orientation='horizontal', save_path=None)
print('Done')
