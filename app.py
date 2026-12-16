
from flask import Flask, render_template, jsonify
from pathlib import Path
import sqlite3
import threading

from preprocessing.clean_data import clean_dataset
from visualizations.charts import create_charts
from database.setup_db import build_database

ROOT = Path(__file__).resolve().parent

app = Flask(__name__)

# Prevent multiple workers from initializing files simultaneously
init_lock = threading.Lock()
initialized = False


def initialize():
    global initialized

    if initialized:
        return

    with init_lock:
        if initialized:
            return

        dataset_dir = ROOT / "dataset"
        database_dir = ROOT / "database"
        charts_dir = ROOT / "static" / "charts"

        dataset_dir.mkdir(parents=True, exist_ok=True)
        database_dir.mkdir(parents=True, exist_ok=True)
        charts_dir.mkdir(parents=True, exist_ok=True)

        raw = dataset_dir / "hospital_patients_raw.csv"
        cleaned = dataset_dir / "hospital_patients_cleaned.csv"
        db = database_dir / "hospital.db"

        if not raw.exists():
            raise FileNotFoundError(
                f"Raw dataset not found: {raw}"
            )

        if not cleaned.exists():
            clean_dataset(raw, cleaned)

        if not db.exists():
            build_database(cleaned, db)

        create_charts(cleaned, charts_dir)

        initialized = True


def query(sql, params=()):
    initialize()

    db_path = ROOT / "database" / "hospital.db"

    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row

    try:
        return [
            dict(row)
            for row in con.execute(sql, params).fetchall()
        ]
    finally:
        con.close()


@app.route("/")
def index():
    initialize()
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "healthy"}), 200


@app.route("/api/summary")
def summary():
    result = query("""
        SELECT
            COUNT(*) AS total_patients,
            ROUND(AVG(age), 1) AS average_age,
            ROUND(AVG(billing_amount), 2) AS average_bill,
            SUM(
                CASE WHEN admission_type = 'Emergency'
                THEN 1 ELSE 0 END
            ) AS emergency_admissions,
            SUM(
                CASE WHEN appointment_status = 'Completed'
                THEN 1 ELSE 0 END
            ) AS completed_appointments
        FROM patients
    """)

    return jsonify(result[0])


@app.route("/api/diseases")
def diseases():
    return jsonify(query("""
        SELECT disease, COUNT(*) AS patients
        FROM patients
        GROUP BY disease
        ORDER BY patients DESC
    """))


@app.route("/api/departments")
def departments():
    return jsonify(query("""
        SELECT department, COUNT(*) AS admissions
        FROM patients
        GROUP BY department
        ORDER BY admissions DESC
    """))


@app.route("/api/monthly")
def monthly():
    return jsonify(query("""
        SELECT
            strftime('%Y-%m', admission_date) AS month,
            COUNT(*) AS admissions
        FROM patients
        GROUP BY month
        ORDER BY month
    """))


@app.route("/api/patients")
def patients():
    return jsonify(query("""
        SELECT
            patient_id,
            patient_name,
            age,
            gender,
            department,
            disease,
            admission_date,
            admission_type,
            billing_amount,
            appointment_status
        FROM patients
        ORDER BY admission_date DESC
        LIMIT 100
    """))


@app.route("/api/insights")
def insights():
    most = query("""
        SELECT disease, COUNT(*) AS n
        FROM patients
        GROUP BY disease
        ORDER BY n DESC
        LIMIT 1
    """)[0]

    dept = query("""
        SELECT department, COUNT(*) AS n
        FROM patients
        GROUP BY department
        ORDER BY n DESC
        LIMIT 1
    """)[0]

    stay = query("""
        SELECT ROUND(
            AVG(julianday(discharge_date) -
                julianday(admission_date)), 1
        ) AS days
        FROM patients
    """)[0]

    return jsonify([
        f"Most frequently recorded condition: "
        f"{most['disease']} ({most['n']} patient records).",

        f"Department with the most admissions: "
        f"{dept['department']} ({dept['n']} records).",

        f"Average length of stay: {stay['days']} days."
    ])


# Local development only.
# Render starts the app using Gunicorn.
if __name__ == "__main__":
    initialize()
    app.run(host="0.0.0.0", port=5000, debug=False)
