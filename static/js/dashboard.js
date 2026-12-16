const fmt = n => Number(n || 0).toLocaleString("en-IN");
async function loadDashboard(){
  document.getElementById("today").textContent = new Date().toLocaleDateString("en-IN",{day:"numeric",month:"short",year:"numeric"});
  const summary = await fetch("/api/summary").then(r=>r.json());
  document.getElementById("patients").textContent=fmt(summary.total_patients);
  document.getElementById("age").textContent=summary.average_age;
  document.getElementById("bill").textContent=fmt(Math.round(summary.average_bill));
  document.getElementById("emergency").textContent=fmt(summary.emergency_admissions);
  const insights=await fetch("/api/insights").then(r=>r.json());
  document.getElementById("insights").innerHTML=insights.map(x=>`<li>${x}</li>`).join("");
  const patients=await fetch("/api/patients").then(r=>r.json());
  document.getElementById("patientRows").innerHTML=patients.map(p=>`<tr>
    <td>${p.patient_id}</td><td>${p.patient_name}</td><td>${p.age}</td><td>${p.gender}</td>
    <td>${p.department}</td><td>${p.disease}</td><td>${p.admission_date}</td>
    <td>${p.admission_type}</td><td>${fmt(p.billing_amount)}</td><td>${p.appointment_status}</td></tr>`).join("");
}
loadDashboard().catch(e=>{console.error(e);document.getElementById("insights").innerHTML="<li>Could not load dashboard data. Check that the Flask server is running.</li>"});
