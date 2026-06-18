-- Hospital Management System -- SQLite schema (reference)
-- This is created automatically by db.init_db(); kept here for documentation.

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,        -- hashed, never plain text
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
