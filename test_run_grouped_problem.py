import cli_interface, pandas as pd
# simulate a dataset with problematic column names
df = pd.DataFrame({"A/B": ["x","y","x"], "C:D": ["a","b","a"]})
# monkeypatch safe_input to choose these columns, horizontal orientation, and stacked format
inputs = iter(["1,2","2","2"])
cli_interface.safe_input = lambda prompt='': (print(prompt, end=''), next(inputs))[1]
print('Running run_grouped with problematic column names...')
cli_interface.run_grouped(df)
print('Done')
