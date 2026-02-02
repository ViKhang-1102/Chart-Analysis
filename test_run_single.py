import cli_interface, pandas as pd

df = pd.DataFrame({'Q1':['Yes','No','Yes','Yes','No','Yes']})
# monkeypatch safe_input to choose column 1 and orientation Vertical
inputs = iter(['1','2'])
def fake_input(prompt=''):
    print(prompt, end='')
    try:
        val = next(inputs)
        print(val)
        return val
    except StopIteration:
        return ''

cli_interface.safe_input = fake_input
cli_interface.run_single(df)
print('Done')
