"""
Optional demo data so the dashboard isn't empty.

- Run directly:        python seed_demo.py
- Import + call:        from seed_demo import seed_demo; seed_demo()

Safe to call repeatedly -- it skips if doctors already exist.
"""

import db


def seed_demo():
    """Populate the database with a little sample data (idempotent)."""
    db.init_db()

    if db.list_doctors():
        return False  # already has data

    d1 = db.add_doctor("Dr. Asha Nathan", "Cardiology", 48, "98400-11111", 700, 120000)
    d2 = db.add_doctor("Dr. Rohit Sharma", "General Physician", 36, "98400-22222", 450, 90000)
    d3 = db.add_doctor("Dr. Meera Iyer", "Pediatrics", 41, "98400-33333", 500, 95000)

    p1 = db.add_patient("John Doe", 32, "Male", "Anna Nagar, Chennai", "90000-10001", d2, "Admitted")
    p2 = db.add_patient("Priya Raman", 28, "Female", "T. Nagar, Chennai", "90000-10002", d1, "Outpatient")
    p3 = db.add_patient("Arjun Kumar", 7, "Male", "Velachery, Chennai", "90000-10003", d3, "Admitted")
    p4 = db.add_patient("Sara Thomas", 54, "Female", "Adyar, Chennai", "90000-10004", d1, "Discharged")

    db.add_appointment(p2, d1, "2026-06-15", "10:30", "Scheduled", "Routine cardiac check")
    db.add_appointment(p3, d3, "2026-06-16", "09:00", "Scheduled", "Fever follow-up")
    db.add_appointment(p4, d1, "2026-06-10", "11:00", "Completed", "Discharge review")

    db.add_bill(p1, 4500, "Pending")
    db.add_bill(p2, 1200, "Paid")
    db.add_bill(p4, 8000, "Paid")

    db.add_staff("Latha Menon", "Nurse", 34, "91000-20001", 32000)
    db.add_staff("Ravi Pillai", "Ward Boy", 29, "91000-20002", 22000)
    db.add_staff("Divya Suresh", "Receptionist", 26, "91000-20003", 28000)
    return True


if __name__ == "__main__":
    added = seed_demo()
    if added:
        print("Demo data added. Log in with admin / admin123 and open the dashboard.")
    else:
        print("Data already present -- skipping demo seed.")
