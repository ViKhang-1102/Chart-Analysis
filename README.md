# Survey Analyzer

Interactive terminal tool for exploratory analysis of survey data stored in Excel files.

## Features
- Choose an Excel file via file dialog or by entering path
- Choose sheet (defaults to first sheet)
- Automatic data inspection (rows, columns, column types, missing values)
- Select columns by index, range, or substring
- Detect and handle multi-select answers (comma, semicolon, pipe)
- Modes:
  - Single-question analysis (bar / pie / line)
  - Grouped questions analysis (grouped or stacked bar)
  - Comparison by group (crosstabs normalized to percent + bar charts)
- Export plots to `plots/` and optional CSV exports for frequency and crosstabs

## Requirements
- Python 3.8+
- pandas, matplotlib, seaborn, openpyxl

Install dependencies:
```
pip install pandas matplotlib seaborn openpyxl
```

## Usage
Run the script in terminal:
```
python survey_analyzer.py
```
Follow the on-screen prompts to select a file and choose analysis options.

All plots are saved inside the `plots/` folder. CSV exports are prompted when relevant.
