import pandas as pd
import cli_interface

# sample excel simulation
df = pd.DataFrame({'Q1':['Yes','No','Yes','Maybe','Yes'],'Q2':['A,B','A','B','A','C']})
# monkeypatch choose_file_dialog and read_excel_sheet usage by calling run_grouped directly
inputs = iter(['1,2', '', ''])
cli_interface.safe_input = lambda prompt='': (print(prompt, end=''), next(inputs))[1]
cli_interface.run_grouped(df)
print('Done')
