-- 1. Total number of patient records
SELECT COUNT(*) AS total_patients FROM patients;

-- 2. Most common diseases
SELECT disease, COUNT(*) AS patient_count
FROM patients GROUP BY disease ORDER BY patient_count DESC;

-- 3. Average patient age
SELECT ROUND(AVG(age), 1) AS average_age FROM patients;

-- 4. Monthly admissions
SELECT strftime('%Y-%m', admission_date) AS month, COUNT(*) AS admissions
FROM patients GROUP BY month ORDER BY month;

-- 5. Department with the highest admissions
SELECT department, COUNT(*) AS admissions
FROM patients GROUP BY department ORDER BY admissions DESC LIMIT 1;

-- 6. Average length of stay by department
SELECT department, ROUND(AVG(length_of_stay), 1) AS avg_stay_days
FROM patients GROUP BY department ORDER BY avg_stay_days DESC;

-- 7. Appointment status breakdown
SELECT appointment_status, COUNT(*) AS total
FROM patients GROUP BY appointment_status ORDER BY total DESC;
