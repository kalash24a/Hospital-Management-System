"""
Hospital Management System -- console (terminal) program.

A menu-driven interface that uses the SAME SQLite database and data layer
(db.py) as the web app. Run:

    python console.py

Default login:  admin / admin123
"""

import db


# ---------------------------------------------------------------------------
# Small input helpers
# ---------------------------------------------------------------------------
def ask(prompt):
    return input(prompt).strip()


def ask_int(prompt, allow_blank=True):
    while True:
        raw = input(prompt).strip()
        if raw == "" and allow_blank:
            return None
        try:
            return int(raw)
        except ValueError:
            print("  Please enter a whole number.")


def pause():
    input("\nPress Enter to continue...")


def line():
    print("-" * 52)


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
def login_or_register():
    while True:
        print("\n==============================================")
        print("        WELCOME TO MEDICARE HOSPITAL")
        print("==============================================")
        print("  1. Log in")
        print("  2. Register")
        print("  3. Exit")
        choice = ask("Choose: ")

        if choice == "1":
            username = ask("Username: ")
            password = ask("Password: ")
            user = db.verify_user(username, password)
            if user:
                print(f"\n  Logged in as {user['username']}.")
                return user["username"]
            print("\n  Invalid username or password.")
        elif choice == "2":
            username = ask("Choose a username: ")
            password = ask("Choose a password: ")
            ok, msg = db.create_user(username, password)
            print(f"\n  {msg}")
        elif choice == "3":
            return None
        else:
            print("  Invalid choice.")


# ---------------------------------------------------------------------------
# Patients
# ---------------------------------------------------------------------------
def patients_menu():
    while True:
        print("\n--- PATIENTS ---")
        print("  1. View all   2. Add   3. Delete   4. Back")
        c = ask("Choose: ")
        if c == "1":
            rows = db.list_patients()
            line()
            if not rows:
                print("  No patients.")
            for p in rows:
                print(f"  #{p['id']:<3} {p['name']:<22} "
                      f"Age {p['age'] if p['age'] is not None else '-':<4} "
                      f"Dr: {p['doctor_name'] or '-':<16} [{p['status']}]")
            line()
            pause()
        elif c == "2":
            name = ask("Name: ")
            age = ask_int("Age: ")
            gender = ask("Gender: ")
            address = ask("Address: ")
            contact = ask("Contact: ")
            print("  Available doctors:")
            for d in db.list_doctors():
                print(f"    #{d['id']} {d['name']}")
            doctor_id = ask_int("Doctor ID (blank for none): ")
            db.add_patient(name, age, gender, address, contact, doctor_id)
            print("  Patient added.")
        elif c == "3":
            pid = ask_int("Patient ID to delete: ", allow_blank=False)
            db.delete_patient(pid)
            print("  Deleted (if it existed).")
        elif c == "4":
            return


# ---------------------------------------------------------------------------
# Doctors
# ---------------------------------------------------------------------------
def doctors_menu():
    while True:
        print("\n--- DOCTORS ---")
        print("  1. View all   2. Add   3. Delete   4. Back")
        c = ask("Choose: ")
        if c == "1":
            rows = db.list_doctors()
            line()
            if not rows:
                print("  No doctors.")
            for d in rows:
                print(f"  #{d['id']:<3} {d['name']:<22} "
                      f"{d['specialization'] or '-':<16} Fees {d['fees']}")
            line()
            pause()
        elif c == "2":
            name = ask("Name: ")
            spec = ask("Specialization: ")
            age = ask_int("Age: ")
            contact = ask("Contact: ")
            fees = ask_int("Fees: ") or 0
            salary = ask_int("Salary: ") or 0
            db.add_doctor(name, spec, age, contact, fees, salary)
            print("  Doctor added.")
        elif c == "3":
            did = ask_int("Doctor ID to delete: ", allow_blank=False)
            db.delete_doctor(did)
            print("  Deleted (if it existed).")
        elif c == "4":
            return


# ---------------------------------------------------------------------------
# Staff
# ---------------------------------------------------------------------------
def staff_menu():
    while True:
        print("\n--- STAFF (nurses & support) ---")
        print("  1. View all   2. Add   3. Delete   4. Back")
        c = ask("Choose: ")
        if c == "1":
            rows = db.list_staff()
            line()
            if not rows:
                print("  No staff.")
            for m in rows:
                print(f"  #{m['id']:<3} {m['name']:<22} {m['role']:<14} "
                      f"Salary {m['salary']}")
            line()
            pause()
        elif c == "2":
            name = ask("Name: ")
            role = ask("Role (Nurse/Receptionist/...): ") or "Nurse"
            age = ask_int("Age: ")
            contact = ask("Contact: ")
            salary = ask_int("Salary: ") or 0
            db.add_staff(name, role, age, contact, salary)
            print("  Staff added.")
        elif c == "3":
            sid = ask_int("Staff ID to delete: ", allow_blank=False)
            db.delete_staff(sid)
            print("  Deleted (if it existed).")
        elif c == "4":
            return


# ---------------------------------------------------------------------------
# Appointments
# ---------------------------------------------------------------------------
def appointments_menu():
    while True:
        print("\n--- APPOINTMENTS ---")
        print("  1. View all   2. Book   3. Cancel   4. Back")
        c = ask("Choose: ")
        if c == "1":
            rows = db.list_appointments()
            line()
            if not rows:
                print("  No appointments.")
            for a in rows:
                print(f"  #{a['id']:<3} {a['patient_name'] or '-':<18} "
                      f"with {a['doctor_name'] or '-':<16} "
                      f"{a['date'] or '-'} {a['time'] or ''} [{a['status']}]")
            line()
            pause()
        elif c == "2":
            patient_id = ask_int("Patient ID: ", allow_blank=False)
            doctor_id = ask_int("Doctor ID (blank for none): ")
            date = ask("Date (YYYY-MM-DD): ")
            time = ask("Time (HH:MM): ")
            db.add_appointment(patient_id, doctor_id, date, time, "Scheduled", "")
            print("  Appointment booked.")
        elif c == "3":
            aid = ask_int("Appointment ID to cancel: ", allow_blank=False)
            db.delete_appointment(aid)
            print("  Cancelled (if it existed).")
        elif c == "4":
            return


# ---------------------------------------------------------------------------
# Billing
# ---------------------------------------------------------------------------
def billing_menu():
    while True:
        print("\n--- BILLING ---")
        print("  1. View all   2. New bill   3. Mark paid   4. Back")
        c = ask("Choose: ")
        if c == "1":
            rows = db.list_bills()
            line()
            if not rows:
                print("  No bills.")
            for b in rows:
                print(f"  #{b['id']:<3} {b['patient_name'] or '-':<20} "
                      f"Rs {b['amount']:<8} [{b['status']}]")
            line()
            pause()
        elif c == "2":
            patient_id = ask_int("Patient ID: ", allow_blank=False)
            amount = ask_int("Amount: ") or 0
            db.add_bill(patient_id, amount)
            print("  Bill created.")
        elif c == "3":
            bid = ask_int("Bill ID to mark paid: ", allow_blank=False)
            db.set_bill_status(bid, "Paid")
            print("  Marked paid.")
        elif c == "4":
            return


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    db.init_db()
    user = login_or_register()
    if not user:
        print("Goodbye.")
        return

    while True:
        print("\n==============================================")
        print(f"  MAIN MENU  (logged in as {user})")
        print("==============================================")
        print("  1. Patients")
        print("  2. Doctors")
        print("  3. Staff")
        print("  4. Appointments")
        print("  5. Billing")
        print("  6. Dashboard summary")
        print("  7. Log out")
        c = ask("Choose: ")

        if c == "1":
            patients_menu()
        elif c == "2":
            doctors_menu()
        elif c == "3":
            staff_menu()
        elif c == "4":
            appointments_menu()
        elif c == "5":
            billing_menu()
        elif c == "6":
            s = db.dashboard_stats()
            line()
            print(f"  Patients:      {s['patients']} ({s['admitted']} admitted)")
            print(f"  Doctors:       {s['doctors']}")
            print(f"  Staff:         {s['staff']}")
            print(f"  Appointments:  {s['appointments']}")
            print(f"  Revenue:       Rs {s['revenue']}")
            print(f"  Outstanding:   Rs {s['outstanding']} ({s['pending_bills']} pending)")
            line()
            pause()
        elif c == "7":
            print("Logged out.")
            return
        else:
            print("  Invalid choice.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
