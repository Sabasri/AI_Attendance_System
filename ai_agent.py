import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from database import get_connection, save_alert, init_db

def get_all_students():
    conn = get_connection()
    students = conn.execute("SELECT * FROM students").fetchall()
    conn.close()
    return [dict(s) for s in students]

def get_attendance_data(days=30):
    conn = get_connection()
    rows = conn.execute("""
        SELECT student_id, name, date, time, status
        FROM attendance
        WHERE date >= date('now', ?)
        ORDER BY date DESC
    """, (f"-{days} days",)).fetchall()
    conn.close()
    return pd.DataFrame([dict(r) for r in rows])

def get_total_working_days(days=30):
    conn = get_connection()
    result = conn.execute("""
        SELECT COUNT(DISTINCT date) as total
        FROM attendance
        WHERE date >= date('now', ?)
    """, (f"-{days} days",)).fetchone()
    conn.close()
    return result["total"] if result["total"] else 1

# ── Analysis 1: Attendance percentage per student ─────────────────
def analyse_attendance_percentage(days=30):
    print("\n── Attendance Percentage (last {} days) ──".format(days))
    students  = get_all_students()
    total_days = get_total_working_days(days)
    df        = get_attendance_data(days)

    results = []
    for s in students:
        sid  = s["student_id"]
        name = s["name"]

        if df.empty:
            present = 0
        else:
            present = len(df[df["student_id"] == sid])

        percent = round((present / total_days) * 100, 1) if total_days > 0 else 0
        status  = "Good" if percent >= 75 else "At Risk" if percent >= 50 else "Critical"

        results.append({
            "student_id" : sid,
            "name"       : name,
            "present"    : present,
            "total_days" : total_days,
            "percentage" : percent,
            "status"     : status
        })

        # Save alert if below 75%
        if percent < 75:
            msg = (f"{name} has only {percent}% attendance "
                   f"({present}/{total_days} days). "
                   f"Status: {status}.")
            save_alert(sid, "Low Attendance", msg)
            print(f"   ⚠ Alert saved for {name}: {percent}%")
        else:
            print(f"   ✅ {name}: {percent}% — Good")

    return results

# ── Analysis 2: Habitual absentee detection ───────────────────────
def detect_habitual_absentees(days=30):
    print("\n── Habitual Absentee Detection ──")
    df = get_attendance_data(days)

    if df.empty:
        print("   No attendance data found.")
        return []

    df["date"]    = pd.to_datetime(df["date"])
    df["weekday"] = df["date"].dt.day_name()

    students = get_all_students()
    results  = []

    for s in students:
        sid  = s["student_id"]
        name = s["name"]
        sdf  = df[df["student_id"] == sid]

        if sdf.empty:
            continue

        # Find which weekdays they most often miss
        present_days = sdf["weekday"].value_counts()
        all_weekdays = ["Monday","Tuesday","Wednesday","Thursday","Friday"]

        missing_days = [d for d in all_weekdays
                        if d not in present_days.index.tolist()]

        if missing_days:
            msg = (f"{name} is frequently absent on: "
                   f"{', '.join(missing_days)}.")
            save_alert(sid, "Habitual Absence", msg)
            results.append({"name": name, "missing_days": missing_days})
            print(f"   ⚠ {name} often misses: {', '.join(missing_days)}")
        else:
            print(f"   ✅ {name}: No habitual absence pattern found")

    return results

# ── Analysis 3: Consecutive absence detection ─────────────────────
def detect_consecutive_absences(days=30, threshold=3):
    print(f"\n── Consecutive Absence Detection (threshold: {threshold} days) ──")
    df       = get_attendance_data(days)
    students = get_all_students()
    results  = []

    if df.empty:
        print("   No attendance data found.")
        return []

    # Get all unique dates in the period
    conn = get_connection()
    all_dates = conn.execute("""
        SELECT DISTINCT date FROM attendance
        WHERE date >= date('now', ?)
        ORDER BY date
    """, (f"-{days} days",)).fetchall()
    conn.close()
    all_dates = [d["date"] for d in all_dates]

    for s in students:
        sid  = s["student_id"]
        name = s["name"]
        present_dates = df[df["student_id"] == sid]["date"].tolist()

        absent_streak = 0
        max_streak    = 0

        for d in all_dates:
            if d not in present_dates:
                absent_streak += 1
                max_streak = max(max_streak, absent_streak)
            else:
                absent_streak = 0

        if max_streak >= threshold:
            msg = (f"{name} had a consecutive absence streak of "
                   f"{max_streak} days.")
            save_alert(sid, "Consecutive Absence", msg)
            results.append({"name": name, "max_streak": max_streak})
            print(f"   ⚠ {name}: max streak of {max_streak} absent days")
        else:
            print(f"   ✅ {name}: No long absence streak")

    return results

# ── Analysis 4: Weekly trend ──────────────────────────────────────
def weekly_trend():
    print("\n── Weekly Attendance Trend ──")
    conn = get_connection()
    rows = conn.execute("""
        SELECT date, COUNT(DISTINCT student_id) as present_count
        FROM attendance
        WHERE date >= date('now', '-7 days')
        GROUP BY date
        ORDER BY date
    """).fetchall()
    conn.close()

    if not rows:
        print("   No data for last 7 days.")
        return []

    for r in rows:
        bar = "█" * r["present_count"]
        print(f"   {r['date']}  {bar}  ({r['present_count']} students)")

    return [dict(r) for r in rows]

# ── Full analysis report ──────────────────────────────────────────
def run_full_analysis():
    print("=" * 50)
    print("   AI AGENT — ATTENDANCE ANALYSIS REPORT")
    print(f"   Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    init_db()

    pct     = analyse_attendance_percentage(days=30)
    habit   = detect_habitual_absentees(days=30)
    consec  = detect_consecutive_absences(days=30, threshold=2)
    trend   = weekly_trend()

    # Summary
    print("\n── Summary ──")
    at_risk  = [s for s in pct if s["status"] in ["At Risk", "Critical"]]
    good     = [s for s in pct if s["status"] == "Good"]

    print(f"   Total students  : {len(pct)}")
    print(f"   Good attendance : {len(good)}")
    print(f"   At risk         : {len(at_risk)}")

    if at_risk:
        print("\n   Students needing attention:")
        for s in at_risk:
            print(f"   → {s['name']} ({s['student_id']})"
                  f" — {s['percentage']}% [{s['status']}]")

    print("\n✅ Analysis complete. Alerts saved to database.")
    print("=" * 50)

    return {
        "attendance_pct"      : pct,
        "habitual_absentees"  : habit,
        "consecutive_absences": consec,
        "weekly_trend"        : trend
    }

if __name__ == "__main__":
    run_full_analysis()