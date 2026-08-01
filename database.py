"""
database.py
------------
Handles SQLite database connection, schema creation, and seed data
for the Smart Attendance Management System.
"""

import sqlite3
import os
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta
import random

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database.db")


def get_db_connection():
    """Return a SQLite connection with row factory set to dict-like rows."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(seed=True):
    """Create all tables if they do not exist, and optionally seed demo data."""
    conn = get_db_connection()
    cur = conn.cursor()

    # ---------- USERS TABLE ----------
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'admin',
            full_name TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ---------- STUDENTS TABLE ----------
    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            year TEXT NOT NULL,
            section TEXT NOT NULL,
            roll_number TEXT,
            phone TEXT,
            email TEXT,
            photo TEXT DEFAULT 'default.png',
            status TEXT DEFAULT 'Active',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ---------- ATTENDANCE TABLE ----------
    cur.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT NOT NULL,
            remarks TEXT,
            marked_by TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
            UNIQUE(student_id, date)
        )
    """)

    # ---------- SETTINGS TABLE ----------
    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            institute_name TEXT DEFAULT 'Smart Institute of Technology',
            logo TEXT DEFAULT 'logo.png',
            theme TEXT DEFAULT 'light',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()

    if seed:
        _seed_data(conn)

    conn.close()


def _seed_data(conn):
    """Populate demo data only if tables are empty. Idempotent."""
    cur = conn.cursor()

    # --- Seed default admin user ---
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)",
            ("admin", generate_password_hash("admin123"), "admin", "System Administrator"),
        )
        cur.execute(
            "INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)",
            ("teacher", generate_password_hash("teacher123"), "teacher", "Demo Teacher"),
        )

    # --- Seed default settings row ---
    cur.execute("SELECT COUNT(*) FROM settings")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO settings (institute_name, logo, theme) VALUES (?, ?, ?)",
                    ("Smart Institute of Technology", "logo.png", "light"))

    # --- Seed demo students ---
    cur.execute("SELECT COUNT(*) FROM students")
    if cur.fetchone()[0] == 0:
        departments = ["Computer Science", "Electronics", "Mechanical", "Civil", "Information Technology"]
        years = ["1st Year", "2nd Year", "3rd Year", "4th Year"]
        sections = ["A", "B", "C"]
        first_names = ["Aarav", "Vivaan", "Aditya", "Ananya", "Diya", "Ishaan", "Kabir", "Meera",
                       "Nisha", "Om", "Priya", "Rohan", "Saanvi", "Tara", "Uday", "Vihaan",
                       "Yash", "Zara", "Kavya", "Arjun", "Riya", "Dev", "Neha", "Karan",
                       "Pooja", "Rahul", "Sneha", "Amit", "Divya", "Manish"]
        last_names = ["Sharma", "Verma", "Iyer", "Nair", "Reddy", "Gupta", "Rao", "Patel",
                      "Menon", "Singh", "Kumar", "Das", "Joshi", "Mehta", "Pillai"]

        students = []
        for i in range(1, 61):
            fname = random.choice(first_names)
            lname = random.choice(last_names)
            dept = random.choice(departments)
            year = random.choice(years)
            section = random.choice(sections)
            sid = f"STU{1000 + i}"
            students.append((
                sid, f"{fname} {lname}", dept, year, section,
                f"{i:03d}", f"9{random.randint(100000000, 999999999)}",
                f"{fname.lower()}.{lname.lower()}{i}@smartinstitute.edu",
                "default.png", "Active"
            ))

        cur.executemany("""
            INSERT INTO students (student_id, name, department, year, section, roll_number,
                                   phone, email, photo, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, students)

        # --- Seed 45 days of attendance history for realistic analytics ---
        cur.execute("SELECT student_id FROM students")
        student_ids = [row[0] for row in cur.fetchall()]

        attendance_rows = []
        today = datetime.now()
        for day_offset in range(45, -1, -1):
            date = today - timedelta(days=day_offset)
            if date.weekday() == 6:  # Skip Sundays
                continue
            date_str = date.strftime("%Y-%m-%d")
            for sid in student_ids:
                # Weighted random status: mostly present, some absent/late
                roll = random.random()
                if roll < 0.78:
                    status = "Present"
                    time_str = f"{random.randint(8, 9):02d}:{random.randint(0, 59):02d}:00"
                elif roll < 0.88:
                    status = "Absent"
                    time_str = "00:00:00"
                elif roll < 0.95:
                    status = "Late"
                    time_str = f"{random.randint(9, 10):02d}:{random.randint(0, 59):02d}:00"
                else:
                    status = "Half Day"
                    time_str = f"{random.randint(8, 12):02d}:{random.randint(0, 59):02d}:00"
                attendance_rows.append((sid, date_str, time_str, status, "", "admin"))

        cur.executemany("""
            INSERT OR IGNORE INTO attendance (student_id, date, time, status, remarks, marked_by)
            VALUES (?, ?, ?, ?, ?, ?)
        """, attendance_rows)

    conn.commit()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully at", DB_PATH)
