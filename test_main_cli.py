import pandas as pd
from pathlib import Path
import cli_interface

# Create sample Excel
df = pd.DataFrame({'Age':['18-24','25-34','18-24','35-44'],'Platform':['A','B','A','C']})
path = Path('sample_test.xlsx')
df.to_excel(path, index=False)

# Monkeypatch choose_file_dialog to return this path
cli_interface.choose_file_dialog = lambda: str(path)

# Monkeypatch safe_input sequence: choose grouped (2), then columns 1,2, orientation 2, format 1, then quit
inputs = iter(['2','1,2','2','1','q'])
def fake_input(prompt=''):
    val = next(inputs)
    print(prompt + val)
    return val
cli_interface.safe_input = fake_input

print('Running main_cli simulation...')
cli_interface.main_cli()
print('Done')
