"""
app.py
------
Smart Attendance Management System — Flask application entry point.
Handles authentication, page routing, and REST-style JSON API endpoints
consumed by AJAX calls in the frontend.
"""

import os
import io
from functools import wraps
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, jsonify, send_file, flash
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from database import get_db_connection, init_db, DB_PATH
import analytics
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
EXPORT_FOLDER = os.path.join(BASE_DIR, "exports")
DATA_FOLDER = os.path.join(BASE_DIR, "data")
ALLOWED_IMAGE_EXT = {"png", "jpg", "jpeg", "gif"}
ALLOWED_IMPORT_EXT = {"csv", "xlsx", "xls"}

# Ensure required runtime directories always exist
for _folder in (UPLOAD_FOLDER, EXPORT_FOLDER, DATA_FOLDER, os.path.join(BASE_DIR, "static", "images")):
    os.makedirs(_folder, exist_ok=True)

app = Flask(__name__)
app.secret_key = "smart-attendance-secret-key-change-in-production"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB upload cap

# Initialize database and seed demo data on first run
init_db(seed=True)


# ----------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------

def login_required(f):
    """Decorator to protect routes that require an authenticated session."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"success": False, "message": "Not authenticated"}), 401
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename, allowed_set):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_set


def get_settings():
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM settings ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    return dict(row) if row else {"institute_name": "Smart Institute of Technology", "logo": "logo.png", "theme": "light"}


# ----------------------------------------------------------------------
# AUTH ROUTES
# ----------------------------------------------------------------------

@app.route("/", methods=["GET"])
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form
        username = data.get("username", "").strip()
        password = data.get("password", "")

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["full_name"] = user["full_name"]
            if request.is_json:
                return jsonify({"success": True, "redirect": url_for("dashboard")})
            return redirect(url_for("dashboard"))
        else:
            if request.is_json:
                return jsonify({"success": False, "message": "Invalid username or password"}), 401
            flash("Invalid username or password", "danger")
            return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ----------------------------------------------------------------------
# PAGE ROUTES
# ----------------------------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", settings=get_settings(), now=datetime.now())


@app.route("/students")
@login_required
def students_page():
    return render_template("students.html", settings=get_settings())


@app.route("/attendance")
@login_required
def attendance_page():
    return render_template("attendance.html", settings=get_settings(), today=datetime.now().strftime("%Y-%m-%d"))


@app.route("/reports")
@login_required
def reports_page():
    return render_template("reports.html", settings=get_settings())


@app.route("/analytics")
@login_required
def analytics_page():
    return render_template("analytics.html", settings=get_settings())


@app.route("/settings")
@login_required
def settings_page():
    return render_template("settings.html", settings=get_settings())


# ----------------------------------------------------------------------
# API: DASHBOARD
# ----------------------------------------------------------------------

@app.route("/api/dashboard/summary")
@login_required
def api_dashboard_summary():
    return jsonify(analytics.get_dashboard_summary())


@app.route("/api/dashboard/recent-activity")
@login_required
def api_recent_activity():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT a.student_id, s.name, a.date, a.time, a.status
        FROM attendance a LEFT JOIN students s ON a.student_id = s.student_id
        ORDER BY a.created_at DESC LIMIT 10
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ----------------------------------------------------------------------
# API: STUDENTS (CRUD)
# ----------------------------------------------------------------------

@app.route("/api/students", methods=["GET"])
@login_required
def api_get_students():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/students", methods=["POST"])
@login_required
def api_add_student():
    data = request.form
    photo_filename = "default.png"

    if "photo" in request.files:
        file = request.files["photo"]
        if file and file.filename and allowed_file(file.filename, ALLOWED_IMAGE_EXT):
            photo_filename = secure_filename(f"{data.get('student_id')}_{file.filename}")
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], photo_filename))

    try:
        conn = get_db_connection()
        conn.execute("""
            INSERT INTO students (student_id, name, department, year, section, roll_number, phone, email, photo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get("student_id"), data.get("name"), data.get("department"),
            data.get("year"), data.get("section"), data.get("roll_number"),
            data.get("phone"), data.get("email"), photo_filename
        ))
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "Student added successfully"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/api/students/<student_id>", methods=["PUT"])
@login_required
def api_update_student(student_id):
    data = request.form if request.form else (request.get_json(silent=True) or {})
    conn = get_db_connection()

    photo_clause = ""
    params = [
        data.get("name"), data.get("department"), data.get("year"),
        data.get("section"), data.get("roll_number"), data.get("phone"), data.get("email"),
    ]

    if "photo" in request.files and request.files["photo"].filename:
        file = request.files["photo"]
        if allowed_file(file.filename, ALLOWED_IMAGE_EXT):
            photo_filename = secure_filename(f"{student_id}_{file.filename}")
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], photo_filename))
            photo_clause = ", photo = ?"
            params.append(photo_filename)

    params.append(student_id)
    conn.execute(f"""
        UPDATE students SET name=?, department=?, year=?, section=?, roll_number=?, phone=?, email=?{photo_clause}
        WHERE student_id = ?
    """, params)
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Student updated successfully"})


@app.route("/api/students/<student_id>", methods=["DELETE"])
@login_required
def api_delete_student(student_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Student deleted successfully"})


@app.route("/api/students/export/<file_format>")
@login_required
def api_export_students(file_format):
    df = analytics.load_students_df()
    filename = f"students_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ 'xlsx' if file_format == 'excel' else 'csv' }"
    filepath = os.path.join(EXPORT_FOLDER, filename)
    analytics.export_dataframe(df, filepath, file_format)
    return send_file(filepath, as_attachment=True, download_name=filename)


@app.route("/api/students/import", methods=["POST"])
@login_required
def api_import_students():
    if "file" not in request.files:
        return jsonify({"success": False, "message": "No file uploaded"}), 400

    file = request.files["file"]
    if not file.filename or not allowed_file(file.filename, ALLOWED_IMPORT_EXT):
        return jsonify({"success": False, "message": "Invalid file type. Use CSV or Excel."}), 400

    filepath = os.path.join(app.config["UPLOAD_FOLDER"], secure_filename(file.filename))
    file.save(filepath)

    try:
        success, error_count, errors = analytics.import_students_from_excel(filepath)
        return jsonify({
            "success": True,
            "message": f"Imported {success} students successfully. {error_count} errors.",
            "errors": errors[:10]
        })
    except Exception as e:
        return jsonify({"success": False, "message": f"Import failed: {str(e)}"}), 400


# ----------------------------------------------------------------------
# API: ATTENDANCE
# ----------------------------------------------------------------------

@app.route("/api/attendance/students-for-marking")
@login_required
def api_students_for_marking():
    """Return all students plus their attendance status for a given date (for the marking grid)."""
    date = request.args.get("date", datetime.now().strftime("%Y-%m-%d"))
    department = request.args.get("department", "all")
    year = request.args.get("year", "all")
    section = request.args.get("section", "all")

    conn = get_db_connection()
    query = "SELECT * FROM students WHERE 1=1"
    params = []
    if department != "all":
        query += " AND department = ?"
        params.append(department)
    if year != "all":
        query += " AND year = ?"
        params.append(year)
    if section != "all":
        query += " AND section = ?"
        params.append(section)
    query += " ORDER BY name"

    students = conn.execute(query, params).fetchall()
    existing = conn.execute("SELECT student_id, status, time FROM attendance WHERE date = ?", (date,)).fetchall()
    conn.close()

    existing_map = {row["student_id"]: {"status": row["status"], "time": row["time"]} for row in existing}
    result = []
    for s in students:
        s_dict = dict(s)
        s_dict["attendance_status"] = existing_map.get(s["student_id"], {}).get("status", "Not Marked")
        s_dict["attendance_time"] = existing_map.get(s["student_id"], {}).get("time", "")
        result.append(s_dict)

    return jsonify(result)


@app.route("/api/attendance/mark", methods=["POST"])
@login_required
def api_mark_attendance():
    """Mark or update attendance for a single student — prevents duplicate entries via UPSERT."""
    data = request.get_json()
    student_id = data.get("student_id")
    date = data.get("date", datetime.now().strftime("%Y-%m-%d"))
    status = data.get("status")
    remarks = data.get("remarks", "")
    time_now = datetime.now().strftime("%H:%M:%S") if status not in ("Absent", "Holiday", "Leave") else "00:00:00"

    conn = get_db_connection()
    conn.execute("""
        INSERT INTO attendance (student_id, date, time, status, remarks, marked_by)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(student_id, date) DO UPDATE SET
            status = excluded.status, time = excluded.time, remarks = excluded.remarks
    """, (student_id, date, time_now, status, remarks, session.get("username")))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": f"Attendance marked as {status}"})


@app.route("/api/attendance/bulk-mark", methods=["POST"])
@login_required
def api_bulk_mark_attendance():
    """Mark the same status for a list of student IDs on a given date."""
    data = request.get_json()
    student_ids = data.get("student_ids", [])
    date = data.get("date", datetime.now().strftime("%Y-%m-%d"))
    status = data.get("status")
    time_now = datetime.now().strftime("%H:%M:%S") if status not in ("Absent", "Holiday", "Leave") else "00:00:00"

    conn = get_db_connection()
    for sid in student_ids:
        conn.execute("""
            INSERT INTO attendance (student_id, date, time, status, remarks, marked_by)
            VALUES (?, ?, ?, ?, '', ?)
            ON CONFLICT(student_id, date) DO UPDATE SET status = excluded.status, time = excluded.time
        """, (sid, date, time_now, status, session.get("username")))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": f"Marked {len(student_ids)} students as {status}"})


@app.route("/api/attendance/history")
@login_required
def api_attendance_history():
    student_id = request.args.get("student_id")
    conn = get_db_connection()
    query = """
        SELECT a.*, s.name, s.department FROM attendance a
        LEFT JOIN students s ON a.student_id = s.student_id
        WHERE 1=1
    """
    params = []
    if student_id:
        query += " AND a.student_id = ?"
        params.append(student_id)
    query += " ORDER BY a.date DESC LIMIT 200"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ----------------------------------------------------------------------
# API: REPORTS
# ----------------------------------------------------------------------

@app.route("/api/reports/generate", methods=["POST"])
@login_required
def api_generate_report():
    data = request.get_json()
    df = analytics.generate_report(
        report_type=data.get("report_type", "daily"),
        start_date=data.get("start_date"),
        end_date=data.get("end_date"),
        department=data.get("department", "all"),
        student_id=data.get("student_id"),
    )
    if df.empty:
        return jsonify({"columns": [], "data": []})

    df = df.replace({np.nan: None})
    return jsonify({"columns": df.columns.tolist(), "data": df.to_dict("records")})


@app.route("/api/reports/export", methods=["POST"])
@login_required
def api_export_report():
    data = request.get_json()
    df = analytics.generate_report(
        report_type=data.get("report_type", "daily"),
        start_date=data.get("start_date"),
        end_date=data.get("end_date"),
        department=data.get("department", "all"),
        student_id=data.get("student_id"),
    )
    file_format = data.get("format", "csv")
    filename = f"report_{data.get('report_type')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    if file_format == "pdf":
        filepath = os.path.join(EXPORT_FOLDER, filename + ".pdf")
        _export_pdf(df, filepath, data.get("report_type", "Report").title())
    elif file_format == "excel":
        filepath = os.path.join(EXPORT_FOLDER, filename + ".xlsx")
        analytics.export_dataframe(df, filepath, "excel")
    else:
        filepath = os.path.join(EXPORT_FOLDER, filename + ".csv")
        analytics.export_dataframe(df, filepath, "csv")

    return send_file(filepath, as_attachment=True, download_name=os.path.basename(filepath))


def _export_pdf(df, filepath, title):
    """Render a DataFrame as a simple table PDF using reportlab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    doc = SimpleDocTemplate(filepath, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    elements = [Paragraph(f"Smart Attendance System — {title}", styles["Title"]), Spacer(1, 12)]

    if df.empty:
        elements.append(Paragraph("No data available for the selected filters.", styles["Normal"]))
    else:
        data = [df.columns.tolist()] + df.astype(str).values.tolist()
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4361ee")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f6fb")]),
        ]))
        elements.append(table)

    doc.build(elements)


# ----------------------------------------------------------------------
# API: ANALYTICS
# ----------------------------------------------------------------------

@app.route("/api/analytics/statistics")
@login_required
def api_statistics():
    student_id = request.args.get("student_id")
    return jsonify(analytics.compute_student_statistics(student_id))


@app.route("/api/analytics/heatmap")
@login_required
def api_heatmap():
    return jsonify(analytics.get_attendance_matrix())


@app.route("/api/analytics/top-bottom")
@login_required
def api_top_bottom():
    return jsonify(analytics.get_top_bottom_performers(int(request.args.get("n", 5))))


@app.route("/api/analytics/department-comparison")
@login_required
def api_dept_comparison():
    return jsonify(analytics.get_department_comparison())


@app.route("/api/analytics/prediction")
@login_required
def api_prediction():
    return jsonify(analytics.predict_attendance_trend())


# ----------------------------------------------------------------------
# API: SEARCH / FILTER METADATA
# ----------------------------------------------------------------------

@app.route("/api/meta/filters")
@login_required
def api_meta_filters():
    conn = get_db_connection()
    depts = [r["department"] for r in conn.execute("SELECT DISTINCT department FROM students ORDER BY department").fetchall()]
    years = [r["year"] for r in conn.execute("SELECT DISTINCT year FROM students ORDER BY year").fetchall()]
    sections = [r["section"] for r in conn.execute("SELECT DISTINCT section FROM students ORDER BY section").fetchall()]
    conn.close()
    return jsonify({"departments": depts, "years": years, "sections": sections})


@app.route("/api/search")
@login_required
def api_search():
    q = request.args.get("q", "").strip()
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT * FROM students
        WHERE name LIKE ? OR student_id LIKE ? OR department LIKE ? OR roll_number LIKE ?
        LIMIT 20
    """, (f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%")).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ----------------------------------------------------------------------
# API: SETTINGS
# ----------------------------------------------------------------------

@app.route("/api/settings", methods=["POST"])
@login_required
def api_update_settings():
    institute_name = request.form.get("institute_name")
    theme = request.form.get("theme", "light")
    logo_filename = None

    if "logo" in request.files and request.files["logo"].filename:
        file = request.files["logo"]
        if allowed_file(file.filename, ALLOWED_IMAGE_EXT):
            logo_filename = secure_filename(file.filename)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], logo_filename))

    conn = get_db_connection()
    if logo_filename:
        conn.execute("UPDATE settings SET institute_name=?, theme=?, logo=?, updated_at=CURRENT_TIMESTAMP WHERE id = (SELECT id FROM settings ORDER BY id DESC LIMIT 1)",
                     (institute_name, theme, logo_filename))
    else:
        conn.execute("UPDATE settings SET institute_name=?, theme=?, updated_at=CURRENT_TIMESTAMP WHERE id = (SELECT id FROM settings ORDER BY id DESC LIMIT 1)",
                     (institute_name, theme))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Settings updated successfully"})


@app.route("/api/settings/backup")
@login_required
def api_backup_db():
    return send_file(DB_PATH, as_attachment=True, download_name=f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")


@app.route("/api/settings/restore", methods=["POST"])
@login_required
def api_restore_db():
    if "backup_file" not in request.files:
        return jsonify({"success": False, "message": "No backup file uploaded"}), 400
    file = request.files["backup_file"]
    if not file.filename.endswith(".db"):
        return jsonify({"success": False, "message": "Invalid backup file"}), 400
    file.save(DB_PATH)
    return jsonify({"success": True, "message": "Database restored successfully. Please refresh."})


# ----------------------------------------------------------------------
# ERROR HANDLERS
# ----------------------------------------------------------------------

@app.errorhandler(404)
def not_found(e):
    return render_template("login.html"), 404


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
