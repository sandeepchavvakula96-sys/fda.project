
// ==========================================
// HOSPITAL PATIENT ANALYTICS DASHBOARD
// ==========================================

const API = {
    options: "/api/options",
    summary: "/api/summary",
    patients: "/api/patients",
    charts: "/api/charts",
    insights: "/api/insights",
    export: "/api/export",
    upload: "/api/upload"
};

let charts = {};
let filterTimer = null;

// ==========================================
// HTML ELEMENTS
// ==========================================

const elements = {
    search: document.getElementById("search"),
    disease: document.getElementById("disease"),
    department: document.getElementById("department"),
    gender: document.getElementById("gender"),
    admission: document.getElementById("admission_type"),

    reset: document.getElementById("resetBtn"),

    patients: document.getElementById("patients"),
    age: document.getElementById("age"),
    bill: document.getElementById("bill"),
    emergency: document.getElementById("emergency"),
    completed: document.getElementById("completed"),

    rows: document.getElementById("patientRows"),
    insights: document.getElementById("insights"),

    recordCount: document.getElementById("recordCount"),
    filterStatus: document.getElementById("filterStatus"),

    exportBtn: document.getElementById("exportBtn"),

    uploadForm: document.getElementById("uploadForm"),
    csvFile: document.getElementById("csvFile"),
    uploadMessage: document.getElementById("uploadMessage")
};

// ==========================================
// GENERAL HELPERS
// ==========================================

async function fetchJSON(url, options = {}) {
    const response = await fetch(url, options);

    if (!response.ok) {
        const message = await response.text();
        throw new Error(message || `Request failed: ${response.status}`);
    }

    return response.json();
}

function formatNumber(value) {
    const number = Number(value);

    return Number.isFinite(number)
        ? number.toLocaleString("en-IN", {
            maximumFractionDigits: 2
        })
        : "0";
}

function formatCurrency(value) {
    const number = Number(value);

    return Number.isFinite(number)
        ? number.toLocaleString("en-IN", {
            maximumFractionDigits: 2
        })
        : "0";
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}

function getValue(object, keys, fallback = 0) {
    for (const key of keys) {
        if (
            object &&
            object[key] !== undefined &&
            object[key] !== null
        ) {
            return object[key];
        }
    }

    return fallback;
}

function getArray(data, keys) {
    if (Array.isArray(data)) {
        return data;
    }

    for (const key of keys) {
        if (Array.isArray(data?.[key])) {
            return data[key];
        }
    }

    return [];
}

// ==========================================
// FILTERS
// ==========================================

function getFilters() {
    return {
        search: elements.search.value.trim(),
        disease: elements.disease.value,
        department: elements.department.value,
        gender: elements.gender.value,
        admission_type: elements.admission.value
    };
}

function getQueryString() {
    const params = new URLSearchParams();

    Object.entries(getFilters()).forEach(([key, value]) => {
        if (value) {
            params.set(key, value);
        }
    });

    return params.toString();
}

function getFilteredURL(endpoint) {
    const query = getQueryString();

    return query ? `${endpoint}?${query}` : endpoint;
}

function updateFilterStatus() {
    const active = Object.values(getFilters())
        .filter(value => value !== "").length;

    elements.filterStatus.textContent = active
        ? `${active} filter(s) applied`
        : "Showing all records";
}

function resetFilters() {
    elements.search.value = "";
    elements.disease.value = "";
    elements.department.value = "";
    elements.gender.value = "";
    elements.admission.value = "";

    refreshDashboard();
}

function scheduleRefresh() {
    clearTimeout(filterTimer);

    filterTimer = setTimeout(() => {
        refreshDashboard();
    }, 350);
}

// ==========================================
// LOAD FILTER OPTIONS - FIXED
// ==========================================

function fillSelect(select, values, defaultLabel) {
    const previousValue = select.value;

    select.innerHTML = "";

    const firstOption = document.createElement("option");
    firstOption.value = "";
    firstOption.textContent = defaultLabel;

    select.appendChild(firstOption);

    values.forEach(value => {
        const option = document.createElement("option");

        option.value = value;
        option.textContent = value;

        select.appendChild(option);
    });

    if (values.includes(previousValue)) {
        select.value = previousValue;
    }
}

async function loadOptions() {
    const data = await fetchJSON(API.options);

    // Backend uses singular key: disease
    fillSelect(
        elements.disease,
        getArray(data, ["disease", "diseases"]),
        "All Diseases"
    );

    // Backend uses singular key: department
    fillSelect(
        elements.department,
        getArray(data, ["department", "departments"]),
        "All Departments"
    );

    // Backend uses singular key: gender
    fillSelect(
        elements.gender,
        getArray(data, ["gender", "genders"]),
        "All Genders"
    );

    // Backend uses singular key: admission_type
    fillSelect(
        elements.admission,
        getArray(data, ["admission_type", "admission_types"]),
        "All Types"
    );
}

// ==========================================
// SUMMARY CARDS
// ==========================================

async function loadSummary() {
    const data = await fetchJSON(
        getFilteredURL(API.summary)
    );

    elements.patients.textContent = formatNumber(
        getValue(data, [
            "total_patients",
            "total",
            "total_records",
            "patient_count"
        ])
    );

    elements.age.textContent = formatNumber(
        getValue(data, [
            "average_age",
            "avg_age"
        ])
    );

    // Correct backend field: average_bill
    elements.bill.textContent = formatCurrency(
        getValue(data, [
            "average_bill",
            "average_billing",
            "avg_billing",
            "average_billing_amount"
        ])
    );

    elements.emergency.textContent = formatNumber(
        getValue(data, [
            "emergency_admissions",
            "emergency_count"
        ])
    );

    elements.completed.textContent = formatNumber(
        getValue(data, [
            "completed_appointments",
            "completed_count"
        ])
    );
}

// ==========================================
// PATIENT TABLE
// ==========================================

async function loadPatients() {
    const data = await fetchJSON(
        getFilteredURL(API.patients)
    );

    const patients = getArray(data, [
        "patients",
        "records",
        "data"
    ]);

    elements.recordCount.textContent =
        `${formatNumber(patients.length)} records displayed`;

    if (patients.length === 0) {
        elements.rows.innerHTML = `
            <tr>
                <td colspan="10">No patient records found.</td>
            </tr>
        `;

        return;
    }

    elements.rows.innerHTML = patients.map(patient => `
        <tr>
            <td>${escapeHTML(patient.patient_id)}</td>
            <td>${escapeHTML(patient.patient_name)}</td>
            <td>${escapeHTML(patient.age)}</td>
            <td>${escapeHTML(patient.gender)}</td>
            <td>${escapeHTML(patient.department)}</td>
            <td>${escapeHTML(patient.disease)}</td>
            <td>${escapeHTML(patient.admission_date)}</td>
            <td>${escapeHTML(patient.admission_type)}</td>
            <td>${formatCurrency(patient.billing_amount)}</td>
            <td>${escapeHTML(patient.appointment_status)}</td>
        </tr>
    `).join("");
}

// ==========================================
// CHARTS
// ==========================================

function drawChart(id, type, labels, values, label) {
    const canvas = document.getElementById(id);

    if (!canvas) return;

    if (charts[id]) {
        charts[id].destroy();
    }

    charts[id] = new Chart(canvas, {
        type: type,

        data: {
            labels: labels,

            datasets: [{
                label: label,
                data: values,

                backgroundColor: [
                    "#3268d6",
                    "#36a2a0",
                    "#f4a340",
                    "#9270d5",
                    "#e36b83",
                    "#6d9bd8",
                    "#75b798",
                    "#c58c58"
                ],

                borderColor: "#ffffff",
                borderWidth: 2,
                borderRadius: type === "bar" ? 6 : 0,
                fill: type === "line",
                tension: 0.35
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display:
                        type === "doughnut" ||
                        type === "pie",
                    position: "bottom"
                }
            },

            scales:
                type === "bar" || type === "line"
                    ? {
                        y: {
                            beginAtZero: true
                        }
                    }
                    : {}
        }
    });
}

function chartLabelsValues(data, keys) {
    const rows = getArray(data, keys);

    return {
        labels: rows.map(row =>
            row.label ??
            row.name ??
            row.disease ??
            row.department ??
            row.month ??
            row.gender ??
            "Unknown"
        ),

        values: rows.map(row =>
            Number(
                row.count ??
                row.total ??
                row.value ??
                row.patients ??
                0
            )
        )
    };
}

async function loadCharts() {
    const data = await fetchJSON(
        getFilteredURL(API.charts)
    );

    const disease = chartLabelsValues(data, [
        "disease",
        "diseases",
        "disease_distribution"
    ]);

    const department = chartLabelsValues(data, [
        "department",
        "departments",
        "department_distribution"
    ]);

    const monthly = chartLabelsValues(data, [
        "monthly",
        "monthly_admissions",
        "admissions_by_month"
    ]);

    const gender = chartLabelsValues(data, [
        "gender",
        "genders",
        "gender_distribution"
    ]);

    drawChart(
        "diseaseChart",
        "doughnut",
        disease.labels,
        disease.values,
        "Patients"
    );

    drawChart(
        "departmentChart",
        "bar",
        department.labels,
        department.values,
        "Admissions"
    );

    drawChart(
        "monthlyChart",
        "line",
        monthly.labels,
        monthly.values,
        "Admissions"
    );

    drawChart(
        "genderChart",
        "pie",
        gender.labels,
        gender.values,
        "Patients"
    );
}

// ==========================================
// AUTOMATIC INSIGHTS
// ==========================================

async function loadInsights() {
    const data = await fetchJSON(
        getFilteredURL(API.insights)
    );

    const insights = getArray(data, [
        "insights",
        "data"
    ]);

    if (insights.length === 0) {
        elements.insights.innerHTML =
            "<li>No insights available for this selection.</li>";

        return;
    }

    elements.insights.innerHTML = insights.map(item => {
        const message = typeof item === "string"
            ? item
            : item.message ??
              item.insight ??
              JSON.stringify(item);

        return `<li>${escapeHTML(message)}</li>`;
    }).join("");
}

// ==========================================
// CSV EXPORT
// ==========================================

function updateExportLink() {
    elements.exportBtn.href = getFilteredURL(API.export);
}

// ==========================================
// REFRESH DASHBOARD
// ==========================================

async function refreshDashboard() {
    updateFilterStatus();
    updateExportLink();

    elements.rows.innerHTML = `
        <tr>
            <td colspan="10">Loading patient records...</td>
        </tr>
    `;

    try {
        await Promise.all([
            loadSummary(),
            loadPatients(),
            loadCharts(),
            loadInsights()
        ]);

    } catch (error) {
        console.error("Dashboard error:", error);

        elements.rows.innerHTML = `
            <tr>
                <td colspan="10">
                    Unable to load dashboard data.
                    Please check the backend.
                </td>
            </tr>
        `;

        elements.insights.innerHTML =
            "<li>Insights could not be loaded.</li>";
    }
}

// ==========================================
// CSV UPLOAD
// ==========================================

elements.uploadForm.addEventListener("submit", async event => {
    event.preventDefault();

    const file = elements.csvFile.files[0];

    if (!file) {
        elements.uploadMessage.textContent =
            "Please select a CSV file first.";

        return;
    }

    if (!file.name.toLowerCase().endsWith(".csv")) {
        elements.uploadMessage.textContent =
            "Only CSV files are allowed.";

        return;
    }

    const formData = new FormData();
    formData.append("file", file);

    const submitButton =
        elements.uploadForm.querySelector("button");

    submitButton.disabled = true;
    submitButton.textContent = "Processing...";

    elements.uploadMessage.textContent =
        "Uploading and cleaning your dataset...";

    try {
        const result = await fetchJSON(API.upload, {
            method: "POST",
            body: formData
        });

        elements.uploadMessage.textContent =
            result.message || "Dataset uploaded successfully.";

        elements.csvFile.value = "";

        await loadOptions();
        await refreshDashboard();

    } catch (error) {
        console.error("Upload error:", error);

        elements.uploadMessage.textContent =
            "Upload failed. Check CSV columns and server logs.";

    } finally {
        submitButton.disabled = false;
        submitButton.textContent =
            "Upload and Process CSV";
    }
});

// ==========================================
// EVENT LISTENERS
// ==========================================

elements.search.addEventListener(
    "input",
    scheduleRefresh
);

[
    elements.disease,
    elements.department,
    elements.gender,
    elements.admission
].forEach(select => {
    select.addEventListener(
        "change",
        refreshDashboard
    );
});

elements.reset.addEventListener(
    "click",
    resetFilters
);

// ==========================================
// INITIALIZE DASHBOARD
// ==========================================

async function initializeDashboard() {
    document.getElementById("today").textContent =
        new Date().toLocaleDateString("en-IN", {
            day: "numeric",
            month: "long",
            year: "numeric"
        });

    try {
        await loadOptions();
        await refreshDashboard();

    } catch (error) {
        console.error("Initialization error:", error);

        elements.rows.innerHTML = `
            <tr>
                <td colspan="10">
                    Dashboard initialization failed.
                    Check that Flask is running.
                </td>
            </tr>
        `;
    }
}

initializeDashboard();
