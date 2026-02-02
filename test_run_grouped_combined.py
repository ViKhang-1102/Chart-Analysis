import cli_interface, pandas as pd

df = pd.DataFrame({
    'Q1':['1','2','1','3','2','1'],
    'Q2':['1','3','1','2','2','1']
})
# inputs: choose '1,2', choose mode '2' (combined), choose orientation vertical, choose format 1 grouped
inputs = iter(['1,2','2','1','1'])
cli_interface.safe_input = lambda prompt='': (print(prompt, end=''), next(inputs))[1]
cli_interface.run_grouped(df)
print('Done')
