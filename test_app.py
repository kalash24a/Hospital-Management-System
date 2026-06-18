"""
End-to-end tests for the Hospital Management System.

Runs against a throwaway SQLite database (never touches hospital.db) and
exercises the data layer plus every web route via Flask's test client.

    python test_app.py
"""

import os
import tempfile

# Point the data layer at a temporary DB BEFORE importing app.
import db
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
db.DB_PATH = _tmp.name
db.init_db()

import app as web

passed = 0
failed = 0


def check(label, condition):
    global passed, failed
    if condition:
        passed += 1
        print(f"  PASS  {label}")
    else:
        failed += 1
        print(f"  FAIL  {label}")


def section(title):
    print(f"\n=== {title} ===")


# ---------------------------------------------------------------------------
# Data layer
# ---------------------------------------------------------------------------
section("Data layer")

check("default admin verifies", db.verify_user("admin", "admin123") is not None)
check("wrong password rejected", db.verify_user("admin", "nope") is None)

ok, _ = db.create_user("nurse_amy", "pass1")
check("create user", ok)
ok2, _ = db.create_user("nurse_amy", "pass1")
check("duplicate user rejected", not ok2)
check("new user verifies", db.verify_user("nurse_amy", "pass1") is not None)
check("password is hashed (not plain)",
      db.verify_user("nurse_amy", "pass1")["password_hash"] != "pass1")

did = db.add_doctor("Dr. Rao", "Cardiology", 45, "999", 600, 90000)
check("add doctor returns id", isinstance(did, int) and did > 0)
check("get doctor", db.get_doctor(did)["name"] == "Dr. Rao")
db.update_doctor(did, "Dr. Rao", "Neurology", 46, "999", 700, 95000)
check("update doctor", db.get_doctor(did)["specialization"] == "Neurology")

pid = db.add_patient("John Doe", 30, "Male", "Chennai", "888", did)
check("add patient", db.get_patient(pid)["name"] == "John Doe")
check("patient join shows doctor", db.get_patient(pid)["doctor_name"] == "Dr. Rao")
db.update_patient(pid, "John Doe", 31, "Male", "Chennai", "888", did, "Discharged")
check("update patient status", db.get_patient(pid)["status"] == "Discharged")
check("search finds patient", any(p["id"] == pid for p in db.search_patients("John")))

aid = db.add_appointment(pid, did, "2026-07-01", "10:00", "Scheduled", "checkup")
check("add appointment", db.get_appointment(aid) is not None)
check("appointment join names",
      db.list_appointments()[0]["patient_name"] == "John Doe")

bid = db.add_bill(pid, 1500)
check("add bill pending", db.get_bill(bid)["status"] == "Pending")
db.set_bill_status(bid, "Paid")
check("bill marked paid", db.get_bill(bid)["status"] == "Paid")

sid = db.add_staff("Amy", "Nurse", 28, "777", 30000)
check("add staff", db.get_staff(sid)["name"] == "Amy")

stats = db.dashboard_stats()
check("stats revenue counts paid bill", stats["revenue"] == 1500)
check("stats counts doctor", stats["doctors"] == 1)

# Foreign key: deleting patient cascades to appointments + bills
db.delete_patient(pid)
check("patient deleted", db.get_patient(pid) is None)
check("appointment cascade-deleted", db.get_appointment(aid) is None)
check("bill cascade-deleted", db.get_bill(bid) is None)
# Doctor delete sets patient.doctor_id NULL (no patient now) -- just delete
db.delete_doctor(did)
check("doctor deleted", db.get_doctor(did) is None)
db.delete_staff(sid)
check("staff deleted", db.get_staff(sid) is None)


# ---------------------------------------------------------------------------
# Web routes
# ---------------------------------------------------------------------------
section("Web routes")

web.app.config["TESTING"] = True
web.app.secret_key = "test-key"
c = web.app.test_client()

# Unauthenticated dashboard redirects to login
r = c.get("/dashboard")
check("dashboard requires login (302)", r.status_code == 302)

# Landing + auth pages load
check("landing loads", c.get("/").status_code == 200)
check("login page loads", c.get("/login").status_code == 200)
check("signup page loads", c.get("/signup").status_code == 200)

# Bad login stays on page
r = c.post("/login", data={"username": "admin", "password": "wrong"})
check("bad login no session", b"Invalid" in r.data or r.status_code == 200)

# Good login -> redirect
r = c.post("/login", data={"username": "admin", "password": "admin123"})
check("good login redirects", r.status_code == 302)

# Now authenticated
check("dashboard loads in", c.get("/dashboard").status_code == 200)

# Create a doctor via the web form
r = c.post("/doctors/new", data={
    "name": "Dr. Web", "specialization": "ENT", "age": "50",
    "contact": "123", "fees": "500", "salary": "80000"
}, follow_redirects=True)
check("web add doctor", b"Dr. Web" in r.data)
web_did = db.list_doctors()[0]["id"]

# Create a patient via the web form
r = c.post("/patients/new", data={
    "name": "Web Patient", "age": "25", "gender": "Female",
    "address": "Delhi", "contact": "456", "doctor_id": str(web_did),
    "status": "Admitted"
}, follow_redirects=True)
check("web add patient", b"Web Patient" in r.data)
web_pid = db.list_patients()[0]["id"]

# Edit the patient
r = c.post(f"/patients/{web_pid}/edit", data={
    "name": "Web Patient II", "age": "26", "gender": "Female",
    "address": "Delhi", "contact": "456", "doctor_id": str(web_did),
    "status": "Outpatient"
}, follow_redirects=True)
check("web edit patient", b"Web Patient II" in r.data)

# Search
r = c.get("/patients?q=Web")
check("web search patient", b"Web Patient II" in r.data)

# Appointment
r = c.post("/appointments/new", data={
    "patient_id": str(web_pid), "doctor_id": str(web_did),
    "date": "2026-08-01", "time": "09:30", "status": "Scheduled", "notes": "x"
}, follow_redirects=True)
check("web book appointment", b"Web Patient II" in r.data and r.status_code == 200)

# Billing: create then pay
r = c.post("/billing/new", data={
    "patient_id": str(web_pid), "amount": "2000", "status": "Pending"
}, follow_redirects=True)
check("web create bill", b"2,000" in r.data or b"2000" in r.data)
web_bid = db.list_bills()[0]["id"]
r = c.post(f"/billing/{web_bid}/pay", follow_redirects=True)
check("web pay bill", b"Paid" in r.data)

# Staff
r = c.post("/staff/new", data={
    "name": "Web Nurse", "role": "Nurse", "age": "33",
    "contact": "789", "salary": "35000"
}, follow_redirects=True)
check("web add staff", b"Web Nurse" in r.data)

# Delete paths
web_sid = db.list_staff()[0]["id"]
r = c.post(f"/staff/{web_sid}/delete", follow_redirects=True)
check("web delete staff", b"Web Nurse" not in r.data)
r = c.post(f"/patients/{web_pid}/delete", follow_redirects=True)
check("web delete patient", b"Web Patient II" not in r.data)
r = c.post(f"/doctors/{web_did}/delete", follow_redirects=True)
check("web delete doctor", b"Dr. Web" not in r.data)

# Signup flow
r = c.post("/signup", data={"username": "fresh_user", "password": "abcd"},
           follow_redirects=True)
check("web signup creates user", db.verify_user("fresh_user", "abcd") is not None)

# Logout
r = c.get("/logout", follow_redirects=False)
check("logout redirects", r.status_code == 302)
check("dashboard blocked after logout", c.get("/dashboard").status_code == 302)


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
section("Summary")
print(f"  {passed} passed, {failed} failed")
os.unlink(_tmp.name)
raise SystemExit(1 if failed else 0)
