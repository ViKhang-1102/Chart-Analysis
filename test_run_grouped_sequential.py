import cli_interface, pandas as pd

df = pd.DataFrame({'Age':['18-24','25-34','18-24','35-44','25-34','25-34'],'Platform':['A,B','A','B','A','C','A']})
# Simulate inputs: choose columns 1,2; process mode default (enter); orientation auto (enter)
inputs = iter(['1,2', '', ''])
def fake_input(prompt=''):
    try:
        val = next(inputs)
        print(prompt + val)
        return val
    except StopIteration:
        return ''

cli_interface.safe_input = fake_input
cli_interface.run_grouped(df)
print('Completed test')
