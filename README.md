# Hospital Patient Data Analysis

A Flask + SQLite + Pandas + Matplotlib/Seaborn mini-project. The web dashboard presents patient summary KPIs, five charts, SQL-derived insights and a patient table.

## Important dataset note
`dataset/hospital_patients_raw.csv` is a **synthetic demonstration dataset** generated for this runnable starter project. It is not real patient data and must not be represented as a Kaggle dataset. Before academic submission, download a relevant, legally reusable dataset (for example, a hospital admissions/patient dataset from Kaggle), record its exact URL and license in `DATASET_SOURCE.md`, and replace the raw CSV while preserving the required column names. Do not use identifiable real patient data.

## Run in VS Code (Windows PowerShell)
1. Extract the ZIP and open the `Hospital_Patient_Data_Analysis` folder in VS Code.
2. Open Terminal and run:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python app.py
   ```
3. Open `http://127.0.0.1:5000` in your browser.

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and activate again.

## Processing pipeline
- Remove duplicate patient IDs.
- Normalize inconsistent text capitalization/whitespace.
- Convert invalid ages to missing; impute missing ages with median.
- Impute missing categorical values with mode.
- Cap billing outliers using IQR fences; impute missing bills with median.
- Parse dates, remove rows with invalid dates, derive length of stay and age group.
- Store cleaned records in SQLite table `patients`.

## Required components
- Raw and cleaned CSV files in `dataset/`
- Cleaning pipeline in `preprocessing/clean_data.py`
- SQLite setup in `database/setup_db.py`
- Seven SQL examples in `database/queries.sql`
- Five Matplotlib/Seaborn charts in `visualizations/charts.py`
- Flask API routes in `app.py`
- Responsive dashboard in `templates/` and `static/`

## Regenerate data products
Delete `dataset/hospital_patients_cleaned.csv` and `database/hospital.db`, then run `python app.py`. It will clean the raw CSV, build SQLite and regenerate chart images on startup.

## Limitations
This is an educational analytics demo, not a hospital information system. It has no login, patient editing, encryption, audit trail, or clinical validation. Do not deploy real patient information. KPI and chart outputs are descriptive and do not establish medical conclusions.
