import sqlite3
import pandas as pd

def build_database(csv_path, db_path):
    df = pd.read_csv(csv_path)
    con = sqlite3.connect(db_path)
    df.to_sql("patients", con, if_exists="replace", index=False)
    con.execute("CREATE INDEX IF NOT EXISTS idx_patient_disease ON patients(disease)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_patient_admission ON patients(admission_date)")
    con.commit()
    con.close()

if __name__ == "__main__":
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    build_database(root/"dataset"/"hospital_patients_cleaned.csv",
                   root/"database"/"hospital.db")
    print("SQLite database created.")
