import sqlite3
from datetime import datetime

DB_FILE = "attendance_system.db"

def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Students table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id  TEXT UNIQUE NOT NULL,
            name        TEXT NOT NULL,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Attendance table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id  TEXT NOT NULL,
            name        TEXT NOT NULL,
            date        TEXT NOT NULL,
            time        TEXT NOT NULL,
            status      TEXT DEFAULT 'Present',
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    # Alerts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id  TEXT NOT NULL,
            alert_type  TEXT NOT NULL,
            message     TEXT NOT NULL,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
            is_read     INTEGER DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()
    print("✅ Database initialized: attendance_system.db")

def add_student(student_id, name):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)",
            (student_id, name)
        )
        conn.commit()
        print(f"✅ Student added to DB: {name} ({student_id})")
    except Exception as e:
        print(f"❌ Error adding student: {e}")
    finally:
        conn.close()

def mark_attendance(student_id, name):
    conn = get_connection()
    today = datetime.now().strftime("%Y-%m-%d")
    now   = datetime.now().strftime("%H:%M:%S")

    # Check already marked today
    existing = conn.execute(
        "SELECT id FROM attendance WHERE student_id=? AND date=?",
        (student_id, today)
    ).fetchone()

    if existing:
        print(f"⚠ Already marked: {name}")
        conn.close()
        return False

    conn.execute(
        "INSERT INTO attendance (student_id, name, date, time) VALUES (?, ?, ?, ?)",
        (student_id, name, today, now)
    )
    conn.commit()
    conn.close()
    print(f"✅ Marked present: {name} at {now}")
    return True

def get_attendance_summary(date=None):
    conn = get_connection()
    if not date:
        date = datetime.now().strftime("%Y-%m-%d")
    rows = conn.execute(
        "SELECT * FROM attendance WHERE date=? ORDER BY time",
        (date,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_student_attendance_percent(student_id, days=30):
    conn = get_connection()
    total = conn.execute(
        "SELECT COUNT(DISTINCT date) FROM attendance WHERE date >= date('now', ?)",
        (f"-{days} days",)
    ).fetchone()[0]

    present = conn.execute(
        "SELECT COUNT(*) FROM attendance WHERE student_id=? AND date >= date('now', ?)",
        (student_id, f"-{days} days")
    ).fetchone()[0]

    conn.close()
    return round((present / total * 100), 1) if total > 0 else 0

def save_alert(student_id, alert_type, message):
    conn = get_connection()
    conn.execute(
        "INSERT INTO alerts (student_id, alert_type, message) VALUES (?, ?, ?)",
        (student_id, alert_type, message)
    )
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()

    # Migrate existing CSV students into DB
    import pandas as pd, os
    if os.path.exists("student_data.csv"):
        df = pd.read_csv("student_data.csv")
        df.columns = df.columns.str.strip()
        for _, row in df.iterrows():
            add_student(str(row["ID"]).strip(), str(row["Name"]).strip())
        print(f"✅ Migrated {len(df)} students from CSV to database")

    # Migrate existing attendance CSVs into DB
    import glob
    for csv_file in glob.glob("attendance_*.csv"):
        date = csv_file.replace("attendance_", "").replace(".csv", "")
        att_df = pd.read_csv(csv_file)
        att_df.columns = att_df.columns.str.strip()
        conn = get_connection()
        for _, row in att_df.iterrows():
            conn.execute(
                "INSERT OR IGNORE INTO attendance (student_id, name, date, time) VALUES (?, ?, ?, ?)",
                (str(row.get("ID","")).strip(), str(row["Name"]).strip(), date, str(row["Time"]).strip())
            )
        conn.commit()
        conn.close()
        print(f"✅ Migrated {csv_file} → database")

    print("\nAll done! Database is ready.")