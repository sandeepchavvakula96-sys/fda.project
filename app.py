
from flask import Flask, render_template, jsonify, request, Response
from pathlib import Path
import sqlite3
import threading
import pandas as pd

from preprocessing.clean_data import clean_dataset
from database.setup_db import build_database


# -----------------------------------------
# PROJECT PATHS
# -----------------------------------------

ROOT = Path(__file__).resolve().parent

DB = ROOT / "database" / "hospital.db"
RAW = ROOT / "dataset" / "hospital_patients_raw.csv"
CLEAN = ROOT / "dataset" / "hospital_patients_cleaned.csv"

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

init_lock = threading.Lock()
initialized = False


# -----------------------------------------
# DATABASE INITIALIZATION
# -----------------------------------------

def initialize(force=False):
    global initialized

    with init_lock:

        if initialized and not force:
            return

        (ROOT / "database").mkdir(exist_ok=True)
        (ROOT / "dataset").mkdir(exist_ok=True)

        if not CLEAN.exists():
            if not RAW.exists():
                raise FileNotFoundError("Hospital raw dataset not found.")

            clean_dataset(RAW, CLEAN)

        if force or not DB.exists():
            build_database(CLEAN, DB)

        initialized = True


# -----------------------------------------
# DATABASE CONNECTION
# -----------------------------------------

def connect():
    initialize()

    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row

    return con


# -----------------------------------------
# FILTER FUNCTIONS
# -----------------------------------------

def filters_from_request():

    return {
        "search": request.args.get("search", "").strip(),
        "disease": request.args.get("disease", "").strip(),
        "department": request.args.get("department", "").strip(),
        "gender": request.args.get("gender", "").strip(),
        "admission_type": request.args.get("admission_type", "").strip()
    }


def where_clause(filters):

    clauses = []
    values = []

    for key in (
        "disease",
        "department",
        "gender",
        "admission_type"
    ):

        if filters.get(key):

            clauses.append(f'"{key}" = ?')
            values.append(filters[key])

    if filters.get("search"):

        term = f"%{filters['search']}%"

        clauses.append(
            "(patient_id LIKE ? OR patient_name LIKE ?)"
        )

        values.extend([term, term])

    where = ""

    if clauses:
        where = " WHERE " + " AND ".join(clauses)

    return where, values


# -----------------------------------------
# HOME PAGE
# -----------------------------------------

@app.route("/")
def index():

    initialize()

    return render_template("index.html")


# -----------------------------------------
# HEALTH CHECK
# -----------------------------------------

@app.route("/health")
def health():

    return jsonify({
        "status": "ok",
        "message": "Hospital dashboard is running"
    })


# -----------------------------------------
# FILTER OPTIONS
# -----------------------------------------

@app.route("/api/options")
def options():

    with connect() as con:

        result = {}

        for col in (
            "disease",
            "department",
            "gender",
            "admission_type"
        ):

            rows = con.execute(
                f"""
                SELECT DISTINCT "{col}"
                FROM patients
                WHERE "{col}" IS NOT NULL
                ORDER BY "{col}"
                """
            ).fetchall()

            result[col] = [row[0] for row in rows]

    return jsonify(result)


# -----------------------------------------
# DASHBOARD SUMMARY
# -----------------------------------------

@app.route("/api/summary")
def summary():

    filters = filters_from_request()
    where, values = where_clause(filters)

    with connect() as con:

        row = con.execute(
            f"""
            SELECT
                COUNT(*) AS total_patients,

                ROUND(AVG(age), 1)
                AS average_age,

                ROUND(AVG(billing_amount), 2)
                AS average_bill,

                SUM(
                    CASE
                    WHEN admission_type = 'Emergency'
                    THEN 1 ELSE 0
                    END
                ) AS emergency_admissions,

                SUM(
                    CASE
                    WHEN appointment_status = 'Completed'
                    THEN 1 ELSE 0
                    END
                ) AS completed_appointments

            FROM patients
            {where}
            """,
            values
        ).fetchone()

    return jsonify(dict(row))


# -----------------------------------------
# PATIENT RECORDS
# -----------------------------------------

@app.route("/api/patients")
def patients():

    filters = filters_from_request()
    where, values = where_clause(filters)

    limit = min(
        max(request.args.get("limit", 500, type=int), 1),
        5000
    )

    with connect() as con:

        rows = con.execute(
            f"""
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

            {where}

            ORDER BY admission_date DESC

            LIMIT ?
            """,
            values + [limit]
        ).fetchall()

    return jsonify([dict(row) for row in rows])


# -----------------------------------------
# INTERACTIVE CHART DATA
# -----------------------------------------

@app.route("/api/charts")
def charts():

    filters = filters_from_request()
    where, values = where_clause(filters)

    with connect() as con:

        def grouped(sql):

            rows = con.execute(
                sql.replace("{where}", where),
                values
            ).fetchall()

            return [dict(row) for row in rows]

        result = {

            "diseases": grouped(
                """
                SELECT
                    disease AS label,
                    COUNT(*) AS value

                FROM patients
                {where}

                GROUP BY disease
                ORDER BY value DESC
                """
            ),

            "departments": grouped(
                """
                SELECT
                    department AS label,
                    COUNT(*) AS value

                FROM patients
                {where}

                GROUP BY department
                ORDER BY value DESC
                """
            ),

            "monthly": grouped(
                """
                SELECT
                    strftime('%Y-%m', admission_date) AS label,
                    COUNT(*) AS value

                FROM patients
                {where}

                GROUP BY label
                ORDER BY label
                """
            ),

            "gender": grouped(
                """
                SELECT
                    gender AS label,
                    COUNT(*) AS value

                FROM patients
                {where}

                GROUP BY gender
                ORDER BY value DESC
                """
            )
        }

    return jsonify(result)


# -----------------------------------------
# AUTOMATIC DATA INSIGHTS
# -----------------------------------------

@app.route("/api/insights")
def insights():

    filters = filters_from_request()
    where, values = where_clause(filters)

    with connect() as con:

        most = con.execute(
            f"""
            SELECT disease, COUNT(*) AS n

            FROM patients
            {where}

            GROUP BY disease
            ORDER BY n DESC
            LIMIT 1
            """,
            values
        ).fetchone()

        dept = con.execute(
            f"""
            SELECT department, COUNT(*) AS n

            FROM patients
            {where}

            GROUP BY department
            ORDER BY n DESC
            LIMIT 1
            """,
            values
        ).fetchone()

        stay = con.execute(
            f"""
            SELECT ROUND(
                AVG(
                    julianday(discharge_date)
                    - julianday(admission_date)
                ), 1
            ) AS days

            FROM patients
            {where}
            """,
            values
        ).fetchone()

        result = []

        if most:
            result.append(
                f"Most common recorded condition: "
                f"{most['disease']} ({most['n']} records)."
            )

        if dept:
            result.append(
                f"Busiest department: "
                f"{dept['department']} ({dept['n']} records)."
            )

        if stay and stay["days"] is not None:
            result.append(
                f"Average length of stay: {stay['days']} days."
            )

        result.append(
            "These are descriptive statistics from the selected "
            "dataset, not clinical recommendations."
        )

    return jsonify(result)


# -----------------------------------------
# DOWNLOAD PATIENT DATA AS CSV
# -----------------------------------------

@app.route("/api/export")
def export_csv():

    filters = filters_from_request()
    where, values = where_clause(filters)

    with connect() as con:

        df = pd.read_sql_query(
            f"""
            SELECT *

            FROM patients
            {where}

            ORDER BY admission_date DESC
            """,
            con,
            params=values
        )

    csv_data = df.to_csv(index=False)

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=hospital_patient_records.csv"
        }
    )


# -----------------------------------------
# UPLOAD AND CLEAN CSV DATASET
# -----------------------------------------

@app.route("/api/upload", methods=["POST"])
def upload_csv():

    global initialized

    if "file" not in request.files:

        return jsonify({
            "error": "Please select a CSV file."
        }), 400

    file = request.files["file"]

    if not file.filename.lower().endswith(".csv"):

        return jsonify({
            "error": "Only CSV files are allowed."
        }), 400

    try:

        df = pd.read_csv(file)

        required = {
            "patient_id",
            "patient_name",
            "age",
            "gender",
            "department",
            "disease",
            "admission_date",
            "discharge_date",
            "admission_type",
            "billing_amount",
            "appointment_status"
        }

        missing = sorted(required - set(df.columns))

        if missing:

            return jsonify({
                "error":
                "CSV is missing required columns: "
                + ", ".join(missing)
            }), 400

        df.to_csv(RAW, index=False)

        cleaned = clean_dataset(RAW, CLEAN)

        build_database(CLEAN, DB)

        initialized = True

        return jsonify({
            "message":
            f"Successfully uploaded and cleaned {len(df)} rows. "
            f"{len(cleaned)} records are now available."
        })

    except Exception as exc:

        return jsonify({
            "error": f"Could not process CSV: {str(exc)}"
        }), 400


# -----------------------------------------
# RUN APPLICATION
# -----------------------------------------

if __name__ == "__main__":

    initialize()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
