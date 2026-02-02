import cli_interface
import pandas as pd

# Prepare sample df
df = pd.DataFrame({
    'Age': ['18-24','25-34','18-24','35-44','25-34','18-24'],
    'Platform': ['A','B','A','C','B','A'],
})

# Monkeypatch safe_input to simulate: select '1,2' columns, orientation '2' (horizontal), format '1' (grouped)
inputs = iter(['1,2', '2', '2'])

def fake_input(prompt=''):
    try:
        val = next(inputs)
        print(prompt + val)
        return val
    except StopIteration:
        return ''

# Replace safe_input temporarily
_orig = cli_interface.safe_input
cli_interface.safe_input = fake_input
try:
    cli_interface.run_grouped(df)
    print('run_grouped completed')
finally:
    cli_interface.safe_input = _orig
