"""
Shared SQLite data layer for the Hospital Management System.

Used by BOTH the Flask web app (app.py) and the console program (console.py).
No external database server required -- everything lives in a single file
(hospital.db) created next to this module.

All queries are parameterised (no string concatenation), so the app is safe
from SQL injection.
"""

import os
import sqlite3
from datetime import datetime

from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "hospital.db")


# ---------------------------------------------------------------------------
# Connection helpers
# ---------------------------------------------------------------------------
def connect_db(db_path=None):
    """Return a SQLite connection with row access by column name."""
    conn = sqlite3.connect(db_path or DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------------------
# Schema + seed
# ---------------------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'staff',
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS doctors (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT NOT NULL,
    specialization TEXT,
    age            INTEGER,
    contact        TEXT,
    fees           INTEGER DEFAULT 0,
    salary         INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS patients (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    age         INTEGER,
    gender      TEXT,
    address     TEXT,
    contact     TEXT,
    doctor_id   INTEGER,
    status      TEXT NOT NULL DEFAULT 'Admitted',
    admitted_on TEXT,
    FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS appointments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER,
    doctor_id  INTEGER,
    date       TEXT,
    time       TEXT,
    status     TEXT NOT NULL DEFAULT 'Scheduled',
    notes      TEXT,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id)  REFERENCES doctors(id)  ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS bills (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER,
    amount     INTEGER NOT NULL DEFAULT 0,
    status     TEXT NOT NULL DEFAULT 'Pending',
    created_at TEXT,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS staff (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL,
    role     TEXT NOT NULL DEFAULT 'Nurse',
    age      INTEGER,
    contact  TEXT,
    salary   INTEGER DEFAULT 0
);
"""


def init_db(db_path=None, seed=True):
    """Create tables if missing and seed a default admin user."""
    conn = connect_db(db_path)
    conn.executescript(SCHEMA)
    conn.commit()
    if seed:
        cur = conn.execute("SELECT 1 FROM users WHERE username = ?", ("admin",))
        if cur.fetchone() is None:
            conn.execute(
                "INSERT INTO users (username, password_hash, role, created_at) "
                "VALUES (?, ?, ?, ?)",
                ("admin", generate_password_hash("admin123"), "admin", _now()),
            )
            conn.commit()
    conn.close()


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------------------
# Users / auth
# ---------------------------------------------------------------------------
def create_user(username, password, role="staff"):
    """Register a new user. Returns (ok, message)."""
    conn = connect_db()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, role, created_at) "
            "VALUES (?, ?, ?, ?)",
            (username, generate_password_hash(password), role, _now()),
        )
        conn.commit()
        return True, "Account created."
    except sqlite3.IntegrityError:
        return False, "That username is already taken."
    finally:
        conn.close()


def verify_user(username, password):
    """Return the user row if credentials are valid, else None."""
    conn = connect_db()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    if row and check_password_hash(row["password_hash"], password):
        return row
    return None


# ---------------------------------------------------------------------------
# Generic small helpers
# ---------------------------------------------------------------------------
def _all(query, args=()):
    conn = connect_db()
    rows = conn.execute(query, args).fetchall()
    conn.close()
    return rows


def _one(query, args=()):
    conn = connect_db()
    row = conn.execute(query, args).fetchone()
    conn.close()
    return row


def _run(query, args=()):
    conn = connect_db()
    cur = conn.execute(query, args)
    conn.commit()
    last_id = cur.lastrowid
    conn.close()
    return last_id


# ---------------------------------------------------------------------------
# Doctors
# ---------------------------------------------------------------------------
def list_doctors():
    return _all("SELECT * FROM doctors ORDER BY name")


def get_doctor(doctor_id):
    return _one("SELECT * FROM doctors WHERE id = ?", (doctor_id,))


def add_doctor(name, specialization, age, contact, fees, salary):
    return _run(
        "INSERT INTO doctors (name, specialization, age, contact, fees, salary) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (name, specialization, age, contact, fees, salary),
    )


def update_doctor(doctor_id, name, specialization, age, contact, fees, salary):
    _run(
        "UPDATE doctors SET name=?, specialization=?, age=?, contact=?, "
        "fees=?, salary=? WHERE id=?",
        (name, specialization, age, contact, fees, salary, doctor_id),
    )


def delete_doctor(doctor_id):
    _run("DELETE FROM doctors WHERE id = ?", (doctor_id,))


# ---------------------------------------------------------------------------
# Patients
# ---------------------------------------------------------------------------
def list_patients():
    return _all(
        "SELECT p.*, d.name AS doctor_name "
        "FROM patients p LEFT JOIN doctors d ON p.doctor_id = d.id "
        "ORDER BY p.id DESC"
    )


def get_patient(patient_id):
    return _one(
        "SELECT p.*, d.name AS doctor_name "
        "FROM patients p LEFT JOIN doctors d ON p.doctor_id = d.id "
        "WHERE p.id = ?",
        (patient_id,),
    )


def search_patients(term):
    like = f"%{term}%"
    return _all(
        "SELECT p.*, d.name AS doctor_name "
        "FROM patients p LEFT JOIN doctors d ON p.doctor_id = d.id "
        "WHERE p.name LIKE ? OR CAST(p.id AS TEXT) = ? "
        "ORDER BY p.id DESC",
        (like, term),
    )


def add_patient(name, age, gender, address, contact, doctor_id, status="Admitted"):
    return _run(
        "INSERT INTO patients (name, age, gender, address, contact, doctor_id, "
        "status, admitted_on) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (name, age, gender, address, contact, doctor_id or None, status, _now()),
    )


def update_patient(patient_id, name, age, gender, address, contact, doctor_id, status):
    _run(
        "UPDATE patients SET name=?, age=?, gender=?, address=?, contact=?, "
        "doctor_id=?, status=? WHERE id=?",
        (name, age, gender, address, contact, doctor_id or None, status, patient_id),
    )


def delete_patient(patient_id):
    _run("DELETE FROM patients WHERE id = ?", (patient_id,))


# ---------------------------------------------------------------------------
# Appointments
# ---------------------------------------------------------------------------
def list_appointments():
    return _all(
        "SELECT a.*, p.name AS patient_name, d.name AS doctor_name "
        "FROM appointments a "
        "LEFT JOIN patients p ON a.patient_id = p.id "
        "LEFT JOIN doctors  d ON a.doctor_id  = d.id "
        "ORDER BY a.date DESC, a.time DESC"
    )


def get_appointment(appt_id):
    return _one("SELECT * FROM appointments WHERE id = ?", (appt_id,))


def add_appointment(patient_id, doctor_id, date, time, status, notes):
    return _run(
        "INSERT INTO appointments (patient_id, doctor_id, date, time, status, notes) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (patient_id or None, doctor_id or None, date, time, status, notes),
    )


def update_appointment(appt_id, patient_id, doctor_id, date, time, status, notes):
    _run(
        "UPDATE appointments SET patient_id=?, doctor_id=?, date=?, time=?, "
        "status=?, notes=? WHERE id=?",
        (patient_id or None, doctor_id or None, date, time, status, notes, appt_id),
    )


def delete_appointment(appt_id):
    _run("DELETE FROM appointments WHERE id = ?", (appt_id,))


# ---------------------------------------------------------------------------
# Bills
# ---------------------------------------------------------------------------
def list_bills():
    return _all(
        "SELECT b.*, p.name AS patient_name "
        "FROM bills b LEFT JOIN patients p ON b.patient_id = p.id "
        "ORDER BY b.id DESC"
    )


def get_bill(bill_id):
    return _one("SELECT * FROM bills WHERE id = ?", (bill_id,))


def add_bill(patient_id, amount, status="Pending"):
    return _run(
        "INSERT INTO bills (patient_id, amount, status, created_at) "
        "VALUES (?, ?, ?, ?)",
        (patient_id or None, amount, status, _now()),
    )


def set_bill_status(bill_id, status):
    _run("UPDATE bills SET status = ? WHERE id = ?", (status, bill_id))


def delete_bill(bill_id):
    _run("DELETE FROM bills WHERE id = ?", (bill_id,))


# ---------------------------------------------------------------------------
# Staff (nurses + other workers)
# ---------------------------------------------------------------------------
def list_staff():
    return _all("SELECT * FROM staff ORDER BY role, name")


def get_staff(staff_id):
    return _one("SELECT * FROM staff WHERE id = ?", (staff_id,))


def add_staff(name, role, age, contact, salary):
    return _run(
        "INSERT INTO staff (name, role, age, contact, salary) "
        "VALUES (?, ?, ?, ?, ?)",
        (name, role, age, contact, salary),
    )


def update_staff(staff_id, name, role, age, contact, salary):
    _run(
        "UPDATE staff SET name=?, role=?, age=?, contact=?, salary=? WHERE id=?",
        (name, role, age, contact, salary, staff_id),
    )


def delete_staff(staff_id):
    _run("DELETE FROM staff WHERE id = ?", (staff_id,))


# ---------------------------------------------------------------------------
# Dashboard stats
# ---------------------------------------------------------------------------
def dashboard_stats():
    conn = connect_db()

    def q(sql, a=()):
        return conn.execute(sql, a).fetchone()[0]

    stats = {
        "patients":      q("SELECT COUNT(*) FROM patients"),
        "admitted":      q("SELECT COUNT(*) FROM patients WHERE status = 'Admitted'"),
        "doctors":       q("SELECT COUNT(*) FROM doctors"),
        "staff":         q("SELECT COUNT(*) FROM staff"),
        "appointments":  q("SELECT COUNT(*) FROM appointments"),
        "pending_bills": q("SELECT COUNT(*) FROM bills WHERE status = 'Pending'"),
        "revenue":       q("SELECT COALESCE(SUM(amount), 0) FROM bills WHERE status = 'Paid'"),
        "outstanding":   q("SELECT COALESCE(SUM(amount), 0) FROM bills WHERE status = 'Pending'"),
    }
    conn.close()
    return stats


if __name__ == "__main__":
    init_db()
    print(f"Database ready at: {DB_PATH}")
