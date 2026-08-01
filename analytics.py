"""
analytics.py
------------
All Pandas / NumPy powered data-processing logic lives here:
report generation, statistics, filtering, grouping, and exports.
Keeping this separate from app.py keeps routes thin and logic testable.
"""

import pandas as pd
import numpy as np
from database import get_db_connection
from datetime import datetime, timedelta


# ----------------------------------------------------------------------
# DATA LOADERS
# ----------------------------------------------------------------------

def load_students_df():
    """Load the students table into a pandas DataFrame."""
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM students", conn)
    conn.close()
    return df


def load_attendance_df(start_date=None, end_date=None):
    """Load attendance records, optionally filtered by a date range, joined with student info."""
    conn = get_db_connection()
    query = """
        SELECT a.id, a.student_id, s.name, s.department, s.year, s.section,
               a.date, a.time, a.status, a.remarks
        FROM attendance a
        LEFT JOIN students s ON a.student_id = s.student_id
    """
    params = []
    if start_date and end_date:
        query += " WHERE a.date BETWEEN ? AND ?"
        params = [start_date, end_date]
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
    return df


# ----------------------------------------------------------------------
# DASHBOARD SUMMARY (NumPy-driven stats)
# ----------------------------------------------------------------------

def get_dashboard_summary():
    """Compute the top-card KPIs and chart data for the dashboard."""
    students_df = load_students_df()
    total_students = int(len(students_df))

    today_str = datetime.now().strftime("%Y-%m-%d")
    att_df = load_attendance_df()

    if att_df.empty:
        return {
            "total_students": total_students, "today_present": 0, "today_absent": 0,
            "attendance_pct": 0.0, "today_late": 0, "month_attendance_pct": 0.0,
            "daily_labels": [], "daily_data": [], "weekly_labels": [], "weekly_data": [],
            "monthly_labels": [], "monthly_data": [], "dept_labels": [], "dept_data": [],
            "status_labels": [], "status_data": [],
        }

    today_df = att_df[att_df["date"] == pd.to_datetime(today_str)]
    today_present = int((today_df["status"] == "Present").sum())
    today_absent = int((today_df["status"] == "Absent").sum())
    today_late = int((today_df["status"] == "Late").sum())
    today_total_marked = len(today_df)

    # NumPy: vectorized percentage calculation, guarding divide-by-zero
    attendance_pct = float(np.round((today_present / today_total_marked) * 100, 2)) if today_total_marked else 0.0

    # This month attendance %
    month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_df = att_df[att_df["date"] >= month_start]
    month_present = (month_df["status"].isin(["Present", "Late", "Half Day"])).sum()
    month_attendance_pct = float(np.round((month_present / len(month_df)) * 100, 2)) if len(month_df) else 0.0

    # --- Daily attendance trend (last 14 days) ---
    last_14 = att_df[att_df["date"] >= (datetime.now() - timedelta(days=14))]
    daily_group = last_14[last_14["status"] == "Present"].groupby(
        last_14["date"].dt.strftime("%Y-%m-%d")
    ).size().sort_index()
    daily_labels = daily_group.index.tolist()
    daily_data = daily_group.values.tolist()

    # --- Weekly attendance (last 8 weeks) ---
    last_8w = att_df[att_df["date"] >= (datetime.now() - timedelta(weeks=8))].copy()
    last_8w["week"] = last_8w["date"].dt.strftime("%Y-W%U")
    weekly_group = last_8w[last_8w["status"] == "Present"].groupby("week").size().sort_index()
    weekly_labels = weekly_group.index.tolist()
    weekly_data = weekly_group.values.tolist()

    # --- Monthly attendance (last 6 months) ---
    last_6m = att_df[att_df["date"] >= (datetime.now() - timedelta(days=180))].copy()
    last_6m["month"] = last_6m["date"].dt.strftime("%Y-%m")
    monthly_group = last_6m[last_6m["status"] == "Present"].groupby("month").size().sort_index()
    monthly_labels = monthly_group.index.tolist()
    monthly_data = monthly_group.values.tolist()

    # --- Department-wise attendance (present count, current month) ---
    dept_group = month_df[month_df["status"] == "Present"].groupby("department").size()
    dept_labels = dept_group.index.tolist()
    dept_data = dept_group.values.tolist()

    # --- Status distribution pie (today) ---
    status_group = today_df.groupby("status").size()
    status_labels = status_group.index.tolist()
    status_data = status_group.values.tolist()

    return {
        "total_students": total_students,
        "today_present": today_present,
        "today_absent": today_absent,
        "attendance_pct": attendance_pct,
        "today_late": today_late,
        "month_attendance_pct": month_attendance_pct,
        "daily_labels": daily_labels, "daily_data": daily_data,
        "weekly_labels": weekly_labels, "weekly_data": weekly_data,
        "monthly_labels": monthly_labels, "monthly_data": monthly_data,
        "dept_labels": dept_labels, "dept_data": dept_data,
        "status_labels": status_labels, "status_data": status_data,
    }


# ----------------------------------------------------------------------
# STATISTICAL ANALYSIS (NumPy)
# ----------------------------------------------------------------------

def compute_student_statistics(student_id=None):
    """
    Compute mean, median, mode, variance, std-dev of attendance percentage
    using NumPy, either per-student or across all students.
    """
    att_df = load_attendance_df()
    if att_df.empty:
        return {}

    def pct_present(group):
        total = len(group)
        present = group["status"].isin(["Present", "Late", "Half Day"]).sum()
        return (present / total) * 100 if total else 0

    per_student = att_df.groupby("student_id").apply(pct_present, include_groups=False)
    values = per_student.values.astype(float)

    if values.size == 0:
        return {}

    stats = {
        "mean": float(np.round(np.mean(values), 2)),
        "median": float(np.round(np.median(values), 2)),
        "std_dev": float(np.round(np.std(values), 2)),
        "variance": float(np.round(np.var(values), 2)),
        "min": float(np.round(np.min(values), 2)),
        "max": float(np.round(np.max(values), 2)),
    }

    # Mode via numpy unique + argmax (no scipy dependency)
    rounded = np.round(values, 0)
    unique_vals, counts = np.unique(rounded, return_counts=True)
    stats["mode"] = float(unique_vals[np.argmax(counts)]) if unique_vals.size else 0.0

    if student_id:
        stats["student_pct"] = float(np.round(per_student.get(student_id, 0), 2))

    return stats


def get_attendance_matrix():
    """
    Build a student x date attendance matrix (NumPy array) for heatmap analytics.
    1 = Present/Late/HalfDay, 0 = Absent.
    """
    att_df = load_attendance_df()
    if att_df.empty:
        return {"students": [], "dates": [], "matrix": []}

    last_30 = att_df[att_df["date"] >= (datetime.now() - timedelta(days=30))].copy()
    last_30["present_flag"] = last_30["status"].isin(["Present", "Late", "Half Day"]).astype(int)

    pivot = last_30.pivot_table(
        index="student_id", columns=last_30["date"].dt.strftime("%m-%d"),
        values="present_flag", aggfunc="max", fill_value=0
    )

    matrix = pivot.to_numpy()  # NumPy matrix for vectorized ops
    row_pct = np.round(matrix.mean(axis=1) * 100, 1) if matrix.size else np.array([])

    students_df = load_students_df()
    id_to_name = dict(zip(students_df["student_id"], students_df["name"]))
    student_labels = [id_to_name.get(sid, sid) for sid in pivot.index.tolist()]

    return {
        "students": student_labels,
        "student_ids": pivot.index.tolist(),
        "dates": pivot.columns.tolist(),
        "matrix": matrix.tolist(),
        "row_pct": row_pct.tolist(),
    }


def get_top_bottom_performers(n=5):
    """Return top-N and bottom-N students by attendance percentage."""
    att_df = load_attendance_df()
    students_df = load_students_df()
    if att_df.empty or students_df.empty:
        return {"top": [], "bottom": []}

    def pct_present(group):
        total = len(group)
        present = group["status"].isin(["Present", "Late", "Half Day"]).sum()
        return round((present / total) * 100, 2) if total else 0

    per_student = att_df.groupby("student_id").apply(pct_present, include_groups=False).reset_index()
    per_student.columns = ["student_id", "attendance_pct"]
    merged = per_student.merge(students_df[["student_id", "name", "department"]], on="student_id", how="left")
    merged = merged.sort_values("attendance_pct", ascending=False)

    top = merged.head(n).to_dict("records")
    bottom = merged.tail(n).sort_values("attendance_pct").to_dict("records")
    return {"top": top, "bottom": bottom}


def get_department_comparison():
    """Compare average attendance percentage across departments."""
    att_df = load_attendance_df()
    if att_df.empty:
        return {"labels": [], "data": []}

    dept_stats = att_df.groupby("department").apply(
        lambda g: round((g["status"].isin(["Present", "Late", "Half Day"]).sum() / len(g)) * 100, 2),
        include_groups=False
    ).sort_values(ascending=False)

    return {"labels": dept_stats.index.tolist(), "data": dept_stats.values.tolist()}


def predict_attendance_trend():
    """
    Simple linear-trend prediction (NumPy polyfit) of overall attendance
    percentage for the next 7 days, based on the last 30 days of history.
    This is a lightweight statistical placeholder, not a full ML model.
    """
    att_df = load_attendance_df()
    if att_df.empty:
        return {"labels": [], "actual": [], "predicted": []}

    last_30 = att_df[att_df["date"] >= (datetime.now() - timedelta(days=30))].copy()
    daily = last_30.groupby(last_30["date"].dt.strftime("%Y-%m-%d")).apply(
        lambda g: (g["status"].isin(["Present", "Late", "Half Day"]).sum() / len(g)) * 100,
        include_groups=False
    ).sort_index()

    if len(daily) < 3:
        return {"labels": daily.index.tolist(), "actual": daily.values.tolist(), "predicted": []}

    x = np.arange(len(daily))
    y = daily.values.astype(float)
    coeffs = np.polyfit(x, y, 1)  # linear regression
    poly = np.poly1d(coeffs)

    future_x = np.arange(len(daily), len(daily) + 7)
    predicted = np.clip(poly(future_x), 0, 100)

    last_date = datetime.strptime(daily.index[-1], "%Y-%m-%d")
    future_labels = [(last_date + timedelta(days=i + 1)).strftime("%Y-%m-%d") for i in range(7)]

    return {
        "labels": daily.index.tolist() + future_labels,
        "actual": np.round(y, 2).tolist(),
        "predicted": [None] * len(daily) + np.round(predicted, 2).tolist(),
    }


# ----------------------------------------------------------------------
# REPORT GENERATION (Pandas)
# ----------------------------------------------------------------------

def generate_report(report_type, start_date=None, end_date=None, department=None, student_id=None):
    """
    Generate a report DataFrame based on report_type:
    daily, weekly, monthly, yearly, student, department, late, leave, holiday
    """
    att_df = load_attendance_df(start_date, end_date)
    if att_df.empty:
        return pd.DataFrame()

    if department and department != "all":
        att_df = att_df[att_df["department"] == department]
    if student_id:
        att_df = att_df[att_df["student_id"] == student_id]

    if report_type == "late":
        result = att_df[att_df["status"] == "Late"]
    elif report_type == "leave":
        result = att_df[att_df["status"] == "Leave"]
    elif report_type == "holiday":
        result = att_df[att_df["status"] == "Holiday"]
    elif report_type == "student":
        result = att_df.groupby(["student_id", "name", "department"]).agg(
            total_days=("status", "count"),
            present=("status", lambda s: s.isin(["Present", "Late", "Half Day"]).sum()),
            absent=("status", lambda s: (s == "Absent").sum()),
            late=("status", lambda s: (s == "Late").sum()),
        ).reset_index()
        result["attendance_pct"] = np.round((result["present"] / result["total_days"]) * 100, 2)
    elif report_type == "department":
        result = att_df.groupby("department").agg(
            total_records=("status", "count"),
            present=("status", lambda s: s.isin(["Present", "Late", "Half Day"]).sum()),
            absent=("status", lambda s: (s == "Absent").sum()),
        ).reset_index()
        result["attendance_pct"] = np.round((result["present"] / result["total_records"]) * 100, 2)
    else:
        # daily / weekly / monthly / yearly -> raw filtered records sorted by date
        result = att_df.sort_values("date")
        result["date"] = result["date"].dt.strftime("%Y-%m-%d")

    return result


def export_dataframe(df, filepath, file_format="csv"):
    """Export a DataFrame to CSV or Excel using pandas writers."""
    if file_format == "csv":
        df.to_csv(filepath, index=False)
    elif file_format == "excel":
        df.to_excel(filepath, index=False, engine="openpyxl")
    return filepath


def import_students_from_excel(filepath):
    """
    Import students from an uploaded Excel/CSV file using pandas.
    Expected columns: student_id, name, department, year, section, roll_number, phone, email
    Returns (success_count, error_count, errors_list)
    """
    if filepath.endswith(".csv"):
        df = pd.read_csv(filepath)
    else:
        df = pd.read_excel(filepath, engine="openpyxl")

    # Handle missing values gracefully
    df = df.replace({np.nan: None})
    required_cols = {"student_id", "name", "department", "year", "section"}
    missing_cols = required_cols - set(df.columns.str.lower())
    if missing_cols:
        return 0, len(df), [f"Missing required columns: {', '.join(missing_cols)}"]

    df.columns = [c.lower() for c in df.columns]

    conn = get_db_connection()
    cur = conn.cursor()
    success, errors = 0, []

    for _, row in df.iterrows():
        try:
            cur.execute("""
                INSERT INTO students (student_id, name, department, year, section, roll_number, phone, email)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_id) DO UPDATE SET
                    name=excluded.name, department=excluded.department,
                    year=excluded.year, section=excluded.section
            """, (
                str(row.get("student_id")), str(row.get("name")), str(row.get("department")),
                str(row.get("year")), str(row.get("section")), str(row.get("roll_number", "")),
                str(row.get("phone", "")), str(row.get("email", ""))
            ))
            success += 1
        except Exception as e:
            errors.append(f"Row {row.get('student_id')}: {str(e)}")

    conn.commit()
    conn.close()
    return success, len(errors), errors
