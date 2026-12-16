from flask import Flask, render_template, jsonify
from pathlib import Path
import sqlite3
import pandas as pd
from preprocessing.clean_data import clean_dataset
from visualizations.charts import create_charts
from database.setup_db import build_database

ROOT = Path(__file__).resolve().parent
app = Flask(__name__)

def initialize():
    raw = ROOT / "dataset" / "hospital_patients_raw.csv"
    cleaned = ROOT / "dataset" / "hospital_patients_cleaned.csv"
    db = ROOT / "database" / "hospital.db"
    if not cleaned.exists():
        clean_dataset(raw, cleaned)
    if not db.exists():
        build_database(cleaned, db)
    create_charts(cleaned, ROOT / "static" / "charts")

def query(sql, params=()):
    con = sqlite3.connect(ROOT / "database" / "hospital.db")
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, params).fetchall()]
    finally:
        con.close()

@app.route("/")
def index():
    initialize()
    return render_template("index.html")

@app.route("/api/summary")
def summary():
    initialize()
    result = query("""
      SELECT COUNT(*) total_patients,
             ROUND(AVG(age),1) average_age,
             ROUND(AVG(billing_amount),2) average_bill,
             SUM(CASE WHEN admission_type='Emergency' THEN 1 ELSE 0 END) emergency_admissions,
             SUM(CASE WHEN appointment_status='Completed' THEN 1 ELSE 0 END) completed_appointments
      FROM patients
    """)[0]
    return jsonify(result)

@app.route("/api/diseases")
def diseases():
    initialize()
    return jsonify(query("""SELECT disease, COUNT(*) patients FROM patients
                             GROUP BY disease ORDER BY patients DESC"""))

@app.route("/api/departments")
def departments():
    initialize()
    return jsonify(query("""SELECT department, COUNT(*) admissions FROM patients
                             GROUP BY department ORDER BY admissions DESC"""))

@app.route("/api/monthly")
def monthly():
    initialize()
    return jsonify(query("""SELECT strftime('%Y-%m', admission_date) month,
                             COUNT(*) admissions FROM patients
                             GROUP BY month ORDER BY month"""))

@app.route("/api/patients")
def patients():
    initialize()
    return jsonify(query("""SELECT patient_id, patient_name, age, gender, department,
                             disease, admission_date, admission_type, billing_amount,
                             appointment_status FROM patients
                             ORDER BY admission_date DESC LIMIT 100"""))

@app.route("/api/insights")
def insights():
    initialize()
    most = query("SELECT disease, COUNT(*) n FROM patients GROUP BY disease ORDER BY n DESC LIMIT 1")[0]
    dept = query("SELECT department, COUNT(*) n FROM patients GROUP BY department ORDER BY n DESC LIMIT 1")[0]
    stay = query("SELECT ROUND(AVG(julianday(discharge_date)-julianday(admission_date)),1) days FROM patients")[0]
    return jsonify([
        f"Most frequently recorded condition: {most['disease']} ({most['n']} patient records).",
        f"Department with the most admissions: {dept['department']} ({dept['n']} records).",
        f"Average length of stay: {stay['days']} days."
    ])

if __name__ == "__main__":
    initialize()
    app.run(debug=True)
