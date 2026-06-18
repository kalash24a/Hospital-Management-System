"""
Hospital Management System -- Flask web application.

Run locally:
    python app.py
Then open http://127.0.0.1:5000 in a browser.

Default login:  admin / admin123

Deployment (e.g. Render): served with gunicorn via `gunicorn app:app`.
Set HMS_SECRET_KEY for a stable session key, and HMS_SEED_DEMO=1 to
populate sample data on first boot.
"""

import os
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for, session, flash
)

import db

app = Flask(__name__)
app.secret_key = os.environ.get("HMS_SECRET_KEY", os.urandom(24).hex())

# Ensure the database + tables exist.
db.init_db()

# Optionally seed demo data on boot (handy for a hosted demo).
if os.environ.get("HMS_SEED_DEMO") == "1":
    try:
        from seed_demo import seed_demo
        seed_demo()
    except Exception as exc:  # pragma: no cover - never block startup
        print(f"Demo seed skipped: {exc}")


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user" not in session:
            flash("Please log in to continue.", "warn")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_globals():
    return {"current_user": session.get("user"), "active": request.endpoint}


def _int(value):
    """Parse a form field to int, returning None when blank/invalid."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Public / auth routes
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    if "user" in session:
        return redirect(url_for("dashboard"))
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = db.verify_user(username, password)
        if user:
            session["user"] = user["username"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['username']}.", "ok")
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username and password are required.", "error")
        elif len(password) < 4:
            flash("Password must be at least 4 characters.", "error")
        else:
            ok, msg = db.create_user(username, password)
            flash(msg, "ok" if ok else "error")
            if ok:
                return redirect(url_for("login"))
    return render_template("signup.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "ok")
    return redirect(url_for("home"))


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template(
        "dashboard.html",
        stats=db.dashboard_stats(),
        patients=db.list_patients()[:5],
        appointments=db.list_appointments()[:5],
    )


# ---------------------------------------------------------------------------
# Patients
# ---------------------------------------------------------------------------
@app.route("/patients")
@login_required
def patients():
    term = request.args.get("q", "").strip()
    rows = db.search_patients(term) if term else db.list_patients()
    return render_template("patients.html", patients=rows, q=term)


@app.route("/patients/new", methods=["GET", "POST"])
@login_required
def patient_new():
    if request.method == "POST":
        db.add_patient(
            request.form.get("name", "").strip(),
            _int(request.form.get("age")),
            request.form.get("gender"),
            request.form.get("address"),
            request.form.get("contact"),
            _int(request.form.get("doctor_id")),
            request.form.get("status", "Admitted"),
        )
        flash("Patient added.", "ok")
        return redirect(url_for("patients"))
    return render_template(
        "patient_form.html", patient=None, doctors=db.list_doctors()
    )


@app.route("/patients/<int:pid>/edit", methods=["GET", "POST"])
@login_required
def patient_edit(pid):
    patient = db.get_patient(pid)
    if patient is None:
        flash("Patient not found.", "error")
        return redirect(url_for("patients"))
    if request.method == "POST":
        db.update_patient(
            pid,
            request.form.get("name", "").strip(),
            _int(request.form.get("age")),
            request.form.get("gender"),
            request.form.get("address"),
            request.form.get("contact"),
            _int(request.form.get("doctor_id")),
            request.form.get("status", "Admitted"),
        )
        flash("Patient updated.", "ok")
        return redirect(url_for("patients"))
    return render_template(
        "patient_form.html", patient=patient, doctors=db.list_doctors()
    )


@app.route("/patients/<int:pid>/delete", methods=["POST"])
@login_required
def patient_delete(pid):
    db.delete_patient(pid)
    flash("Patient deleted.", "ok")
    return redirect(url_for("patients"))


# ---------------------------------------------------------------------------
# Doctors
# ---------------------------------------------------------------------------
@app.route("/doctors")
@login_required
def doctors():
    return render_template("doctors.html", doctors=db.list_doctors())


@app.route("/doctors/new", methods=["GET", "POST"])
@login_required
def doctor_new():
    if request.method == "POST":
        db.add_doctor(
            request.form.get("name", "").strip(),
            request.form.get("specialization"),
            _int(request.form.get("age")),
            request.form.get("contact"),
            _int(request.form.get("fees")) or 0,
            _int(request.form.get("salary")) or 0,
        )
        flash("Doctor added.", "ok")
        return redirect(url_for("doctors"))
    return render_template("doctor_form.html", doctor=None)


@app.route("/doctors/<int:did>/edit", methods=["GET", "POST"])
@login_required
def doctor_edit(did):
    doctor = db.get_doctor(did)
    if doctor is None:
        flash("Doctor not found.", "error")
        return redirect(url_for("doctors"))
    if request.method == "POST":
        db.update_doctor(
            did,
            request.form.get("name", "").strip(),
            request.form.get("specialization"),
            _int(request.form.get("age")),
            request.form.get("contact"),
            _int(request.form.get("fees")) or 0,
            _int(request.form.get("salary")) or 0,
        )
        flash("Doctor updated.", "ok")
        return redirect(url_for("doctors"))
    return render_template("doctor_form.html", doctor=doctor)


@app.route("/doctors/<int:did>/delete", methods=["POST"])
@login_required
def doctor_delete(did):
    db.delete_doctor(did)
    flash("Doctor deleted.", "ok")
    return redirect(url_for("doctors"))


# ---------------------------------------------------------------------------
# Appointments
# ---------------------------------------------------------------------------
@app.route("/appointments")
@login_required
def appointments():
    return render_template(
        "appointments.html", appointments=db.list_appointments()
    )


@app.route("/appointments/new", methods=["GET", "POST"])
@login_required
def appointment_new():
    if request.method == "POST":
        db.add_appointment(
            _int(request.form.get("patient_id")),
            _int(request.form.get("doctor_id")),
            request.form.get("date"),
            request.form.get("time"),
            request.form.get("status", "Scheduled"),
            request.form.get("notes"),
        )
        flash("Appointment booked.", "ok")
        return redirect(url_for("appointments"))
    return render_template(
        "appointment_form.html",
        appointment=None,
        patients=db.list_patients(),
        doctors=db.list_doctors(),
    )


@app.route("/appointments/<int:aid>/edit", methods=["GET", "POST"])
@login_required
def appointment_edit(aid):
    appt = db.get_appointment(aid)
    if appt is None:
        flash("Appointment not found.", "error")
        return redirect(url_for("appointments"))
    if request.method == "POST":
        db.update_appointment(
            aid,
            _int(request.form.get("patient_id")),
            _int(request.form.get("doctor_id")),
            request.form.get("date"),
            request.form.get("time"),
            request.form.get("status", "Scheduled"),
            request.form.get("notes"),
        )
        flash("Appointment updated.", "ok")
        return redirect(url_for("appointments"))
    return render_template(
        "appointment_form.html",
        appointment=appt,
        patients=db.list_patients(),
        doctors=db.list_doctors(),
    )


@app.route("/appointments/<int:aid>/delete", methods=["POST"])
@login_required
def appointment_delete(aid):
    db.delete_appointment(aid)
    flash("Appointment cancelled.", "ok")
    return redirect(url_for("appointments"))


# ---------------------------------------------------------------------------
# Billing
# ---------------------------------------------------------------------------
@app.route("/billing")
@login_required
def billing():
    return render_template("billing.html", bills=db.list_bills())


@app.route("/billing/new", methods=["GET", "POST"])
@login_required
def bill_new():
    if request.method == "POST":
        db.add_bill(
            _int(request.form.get("patient_id")),
            _int(request.form.get("amount")) or 0,
            request.form.get("status", "Pending"),
        )
        flash("Bill created.", "ok")
        return redirect(url_for("billing"))
    return render_template("bill_form.html", patients=db.list_patients())


@app.route("/billing/<int:bid>/pay", methods=["POST"])
@login_required
def bill_pay(bid):
    db.set_bill_status(bid, "Paid")
    flash("Bill marked as paid.", "ok")
    return redirect(url_for("billing"))


@app.route("/billing/<int:bid>/delete", methods=["POST"])
@login_required
def bill_delete(bid):
    db.delete_bill(bid)
    flash("Bill deleted.", "ok")
    return redirect(url_for("billing"))


# ---------------------------------------------------------------------------
# Staff
# ---------------------------------------------------------------------------
@app.route("/staff")
@login_required
def staff():
    return render_template("staff.html", staff=db.list_staff())


@app.route("/staff/new", methods=["GET", "POST"])
@login_required
def staff_new():
    if request.method == "POST":
        db.add_staff(
            request.form.get("name", "").strip(),
            request.form.get("role", "Nurse"),
            _int(request.form.get("age")),
            request.form.get("contact"),
            _int(request.form.get("salary")) or 0,
        )
        flash("Staff member added.", "ok")
        return redirect(url_for("staff"))
    return render_template("staff_form.html", member=None)


@app.route("/staff/<int:sid>/edit", methods=["GET", "POST"])
@login_required
def staff_edit(sid):
    member = db.get_staff(sid)
    if member is None:
        flash("Staff member not found.", "error")
        return redirect(url_for("staff"))
    if request.method == "POST":
        db.update_staff(
            sid,
            request.form.get("name", "").strip(),
            request.form.get("role", "Nurse"),
            _int(request.form.get("age")),
            request.form.get("contact"),
            _int(request.form.get("salary")) or 0,
        )
        flash("Staff member updated.", "ok")
        return redirect(url_for("staff"))
    return render_template("staff_form.html", member=member)


@app.route("/staff/<int:sid>/delete", methods=["POST"])
@login_required
def staff_delete(sid):
    db.delete_staff(sid)
    flash("Staff member deleted.", "ok")
    return redirect(url_for("staff"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
