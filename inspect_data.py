from pathlib import Path
import pandas as pd



PROJECT_FOLDER = Path(__file__).parent
DATA_FOLDER = PROJECT_FOLDER / "data"
WORKBOOK_PATH = DATA_FOLDER / "Synthetic_Pending_MC_Application_Report.xlsx"

print("Project folder:", PROJECT_FOLDER)
print("Workbook path:", WORKBOOK_PATH)
print("Workbook exists:", WORKBOOK_PATH.exists())

excel_file = pd.ExcelFile(WORKBOOK_PATH)

print("\nWorksheet names:")
for sheet_name in excel_file.sheet_names:
    print("_", sheet_name)

worksheets = pd.read_excel(
    WORKBOOK_PATH,
    sheet_name=None,
)

print("\nWorksheet dimensions:")

for sheet_name, dataframe in worksheets.items():
    row_count = dataframe.shape[0]
    column_count = dataframe.shape[1]

    print(
        f"{sheet_name}: "
        f"{row_count:,} rows and {column_count} columns"
    )

for sheet_name, dataframe in worksheets.items():
    print(f"\nColumns in '{sheet_name}':")

    for column_name in dataframe.columns:
        print("-", column_name)