# Smart Attendance Management System

A modern, full-stack **Attendance Management System** built with **Flask, Pandas, NumPy, SQLite, Bootstrap 5, and Chart.js**. Designed to look and feel like commercial software — glassmorphism login, animated dashboards, and data-driven analytics.

![Status](https://img.shields.io/badge/status-production--ready-brightgreen) ![Python](https://img.shields.io/badge/python-3.10+-blue) ![Flask](https://img.shields.io/badge/flask-3.x-black)

---

## ✨ Features

### Authentication
- Glassmorphism login screen with animated gradient background and floating particles
- Light / dark mode toggle (persisted via `localStorage`)
- Remember-me checkbox, forgot-password UI, password visibility toggle
- Session-based auth with role support (admin / teacher)

### Dashboard
- Animated KPI counters: total students, present/absent today, attendance %, late count, monthly %
- Chart.js visualizations: daily trend (line), status breakdown (doughnut), weekly (bar), monthly (bar), department (polar area)
- Live clock, mini calendar, recent activity feed

### Student Management
- Full CRUD with photo upload
- Search (instant, debounced) + filter by department / year / section
- Import from CSV/Excel (Pandas-powered, upserts on duplicate `student_id`)
- Export to CSV / Excel

### Attendance Module
- Date + department/year/section filtered marking grid
- Per-student status buttons: Present, Absent, Late, Half Day, Holiday, Leave
- Bulk selection + bulk-mark actions, "mark all present" shortcut
- Duplicate-safe via SQL `UNIQUE(student_id, date)` + `ON CONFLICT` upsert
- Attendance history endpoint

### Reports (Pandas)
- Daily / weekly / monthly / yearly / student / department / late / leave / holiday reports
- Filter by date range and department
- Export as CSV, Excel, or PDF (ReportLab)

### Analytics (NumPy)
- Mean, median, mode, variance, standard deviation of attendance %
- Top performers / students needing attention (bottom N)
- Department comparison bar chart
- 30-day attendance heatmap (vectorized NumPy matrix)
- 7-day linear trend prediction (`np.polyfit`)

### Settings
- Institute name & logo branding
- Theme switch
- Database backup (download `.db`) and restore (upload `.db`)

---

## 🛠 Tech Stack

| Layer      | Technology                                              |
|------------|-----------------------------------------------------------|
| Frontend   | HTML5, CSS3, Bootstrap 5, JavaScript (vanilla + jQuery), Chart.js, DataTables, SweetAlert2, FontAwesome |
| Backend    | Python, Flask                                            |
| Data       | Pandas, NumPy                                             |
| Database   | SQLite                                                     |
| Reports    | ReportLab (PDF), openpyxl (Excel)                          |

---

## 📁 Folder Structure

```
SmartAttendance/
│   app.py                 # Flask app: routes + REST API
│   database.py             # Schema creation + demo data seeding
│   analytics.py             # Pandas/NumPy report & stats logic
│   requirements.txt
│   database.db              # SQLite database (auto-created)
│   README.md
│
├── static/
│   ├── css/style.css        # Global styles (glassmorphism, dark mode, cards)
│   ├── js/
│   │   ├── app.js            # Shared: theme, clock, sidebar
│   │   ├── dashboard.js
│   │   ├── students.js
│   │   ├── attendance.js
│   │   ├── reports.js
│   │   ├── analytics.js
│   │   └── settings.js
│   └── images/               # Logos, default avatar
│
├── templates/
│   ├── login.html
│   ├── dashboard.html
│   ├── students.html
│   ├── attendance.html
│   ├── reports.html
│   ├── analytics.html
│   ├── settings.html
│   ├── _sidebar.html         # Shared nav partial
│   └── _topbar.html          # Shared topbar partial
│
├── uploads/                  # Student photos, imported files, logos
├── exports/                  # Generated CSV/Excel/PDF reports
└── data/                     # Reserved for future data artifacts
```

---

## 🚀 Installation & How to Run

1. **Clone or extract the project**, then move into the folder:
   ```bash
   cd SmartAttendance
   ```

2. **(Recommended) Create a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```
   The database (`database.db`) is created and seeded automatically on first run — 60 demo students and 45 days of realistic attendance history.

5. **Open your browser:**
   ```
   http://localhost:5000
   ```

### Demo credentials
| Username | Password    | Role    |
|----------|-------------|---------|
| admin    | admin123    | Admin   |
| teacher  | teacher123  | Teacher |

---

## 📋 Requirements

- Python 3.10+
- See `requirements.txt`:
  - Flask, Werkzeug
  - pandas, numpy
  - openpyxl (Excel I/O)
  - reportlab (PDF generation)

---

## 🗄 Database Schema

**students** — `id, student_id, name, department, year, section, roll_number, phone, email, photo, status, created_at`

**attendance** — `id, student_id, date, time, status, remarks, marked_by, created_at` (unique on `student_id + date`)

**users** — `id, username, password (hashed), role, full_name, created_at`

**settings** — `id, institute_name, logo, theme, updated_at`

---

## 📸 Screenshots

> Add screenshots here after running the app locally:
> - `screenshots/login.png` — Glassmorphism login screen
> - `screenshots/dashboard.png` — KPI cards + charts
> - `screenshots/students.png` — Student management table
> - `screenshots/attendance.png` — Attendance marking grid
> - `screenshots/analytics.png` — Heatmap & predictions

---

## 🔮 Future Improvements

- QR code / barcode-based check-in
- Face recognition attendance capture
- Email/SMS report delivery
- Full role-based permission system (admin vs teacher vs student views)
- ML-based attendance risk prediction (replacing the current linear-trend model)
- Multi-institute / multi-tenant support
- REST API authentication tokens for external integrations

---

## 📝 Notes

- This build ships with a **development Flask server**. For production, run behind **Gunicorn + Nginx** and set a proper `SECRET_KEY` via environment variable.
- Demo data is regenerated only if the `students` table is empty, so re-running `app.py` won't duplicate data.
- All monetary/production credentials in this README are for local demo purposes only — change the `admin` password before any real deployment.
