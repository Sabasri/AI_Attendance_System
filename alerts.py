import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from database import get_connection, save_alert, init_db
from ai_agent import get_attendance_data, get_all_students

# ── Prediction 1: Who is likely absent tomorrow ───────────────────
def predict_tomorrow_absences():
    print("\n── Predicting Tomorrow's Absences ──")
    df       = get_attendance_data(days=30)
    students = get_all_students()

    tomorrow         = datetime.now() + timedelta(days=1)
    tomorrow_weekday = tomorrow.strftime("%A")
    tomorrow_date    = tomorrow.strftime("%Y-%m-%d")

    print(f"   Tomorrow is: {tomorrow_weekday} ({tomorrow_date})")

    predictions = []

    if df.empty:
        print("   Not enough data to predict.")
        return predictions

    df["date"]    = pd.to_datetime(df["date"])
    df["weekday"] = df["date"].dt.day_name()

    for s in students:
        sid  = s["student_id"]
        name = s["name"]
        sdf  = df[df["student_id"] == sid]

        if sdf.empty:
            continue

        # Count how many times present on this weekday
        weekday_df      = sdf[sdf["weekday"] == tomorrow_weekday]
        total_weekdays  = len(df[df["weekday"] == tomorrow_weekday]["date"].unique())
        present_count   = len(weekday_df)

        absence_rate = round(
            ((total_weekdays - present_count) / total_weekdays) * 100, 1
        ) if total_weekdays > 0 else 0

        # Check recent streak (last 3 days absent)
        recent_dates = sorted(df["date"].unique())[-3:]
        recent_present = sdf[sdf["date"].isin(recent_dates)]
        recent_streak  = len(recent_dates) - len(recent_present)

        # Predict absent if absence rate > 50% on this weekday
        # OR missing last 2+ days in a row
        likely_absent = absence_rate > 50 or recent_streak >= 2

        if likely_absent:
            reason = []
            if absence_rate > 50:
                reason.append(
                    f"absent {absence_rate}% of {tomorrow_weekday}s"
                )
            if recent_streak >= 2:
                reason.append(f"missing last {recent_streak} days")

            msg = (f"{name} is likely to be absent tomorrow "
                   f"({tomorrow_weekday}). Reason: {', '.join(reason)}.")
            save_alert(sid, "Absence Prediction", msg)
            predictions.append({
                "name"        : name,
                "student_id"  : sid,
                "absence_rate": absence_rate,
                "recent_streak": recent_streak,
                "reason"      : reason
            })
            print(f"   ⚠ {name} likely ABSENT — {', '.join(reason)}")
        else:
            print(f"   ✅ {name} likely present tomorrow")

    return predictions

# ── Prediction 2: At-risk students (below 75%) ────────────────────
def predict_at_risk_students(threshold=75, days=30):
    print(f"\n── At-Risk Students (below {threshold}% attendance) ──")
    students   = get_all_students()
    df         = get_attendance_data(days)
    results    = []

    conn = get_connection()
    total_days = conn.execute("""
        SELECT COUNT(DISTINCT date) as total FROM attendance
        WHERE date >= date('now', ?)
    """, (f"-{days} days",)).fetchone()["total"]
    conn.close()

    if total_days == 0:
        print("   No attendance data yet — need more days recorded.")
        return results

    for s in students:
        sid  = s["student_id"]
        name = s["name"]

        present = 0 if df.empty else len(df[df["student_id"] == sid])
        percent = round((present / total_days) * 100, 1)

        # Project end-of-month safely
        today         = datetime.now()
        days_passed   = today.day
        days_left     = max(30 - days_passed, 0)
        future_total  = total_days + days_left

        # Avoid division by zero
        if future_total > 0:
            projected = round(
                ((present + days_left) / future_total) * 100, 1
            )
        else:
            projected = percent

        if percent < threshold:
            risk_level = "Critical" if percent < 50 else "At Risk"
            msg = (f"{name} has {percent}% attendance. "
                   f"Projected end-of-month: {projected}%. "
                   f"Risk level: {risk_level}.")
            save_alert(sid, "At Risk", msg)
            results.append({
                "name"      : name,
                "student_id": sid,
                "percent"   : percent,
                "projected" : projected,
                "risk_level": risk_level
            })
            print(f"   ⚠ {name}: {percent}% now → projected {projected}%"
                  f" [{risk_level}]")
        else:
            print(f"   ✅ {name}: {percent}% — Safe")

    return results

# ── Prediction 3: Dropout risk score ─────────────────────────────
def calculate_dropout_risk():
    print("\n── Dropout Risk Score ──")
    students = get_all_students()
    df       = get_attendance_data(days=30)
    results  = []

    if df.empty:
        print("   No data available.")
        return results

    df["date"]    = pd.to_datetime(df["date"])
    df["weekday"] = df["date"].dt.day_name()

    conn = get_connection()
    total_days = conn.execute("""
        SELECT COUNT(DISTINCT date) as total FROM attendance
        WHERE date >= date('now', '-30 days')
    """).fetchone()["total"]
    conn.close()

    for s in students:
        sid  = s["student_id"]
        name = s["name"]
        sdf  = df[df["student_id"] == sid]

        score = 0  # 0 = safe, 100 = high dropout risk

        # Factor 1: Low attendance (weight: 40)
        present = len(sdf)
        pct     = (present / total_days * 100) if total_days > 0 else 0
        if pct < 50:
            score += 40
        elif pct < 75:
            score += 20

        # Factor 2: Recent absence streak (weight: 30)
        recent_dates   = sorted(df["date"].unique())[-5:]
        recent_present = len(sdf[sdf["date"].isin(recent_dates)])
        recent_absent  = len(recent_dates) - recent_present
        score += min(recent_absent * 10, 30)

        # Factor 3: Habitual weekday absence (weight: 30)
        all_weekdays   = ["Monday","Tuesday","Wednesday","Thursday","Friday"]
        present_days   = sdf["weekday"].unique().tolist()
        missing_days   = [d for d in all_weekdays if d not in present_days]
        score += min(len(missing_days) * 6, 30)

        risk_label = (
            "High Risk"   if score >= 60 else
            "Medium Risk" if score >= 30 else
            "Low Risk"
        )

        if score >= 30:
            msg = (f"{name} has a dropout risk score of {score}/100. "
                   f"Level: {risk_label}.")
            save_alert(sid, "Dropout Risk", msg)

        results.append({
            "name"      : name,
            "student_id": sid,
            "score"     : score,
            "risk_label": risk_label,
            "attendance": round(pct, 1)
        })

        bar   = "█" * (score // 10) + "░" * (10 - score // 10)
        print(f"   {name}: [{bar}] {score}/100 — {risk_label}")

    return results

# ── Show all unread alerts from DB ────────────────────────────────
def show_all_alerts():
    print("\n── All Alerts in Database ──")
    conn  = get_connection()
    alerts = conn.execute("""
        SELECT * FROM alerts
        ORDER BY created_at DESC
        LIMIT 20
    """).fetchall()
    conn.close()

    if not alerts:
        print("   No alerts found.")
        return

    for a in alerts:
        icon = "🔴" if "Critical" in a["alert_type"] or "Dropout" in a["alert_type"] else "⚠"
        print(f"   {icon} [{a['alert_type']}] {a['message']}")
        print(f"      Student: {a['student_id']} | Time: {a['created_at']}")

# ── Run all predictions ───────────────────────────────────────────
def run_all_predictions():
    print("=" * 55)
    print("   AI ATTENDANCE — PREDICTIONS & ALERTS")
    print(f"   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 55)

    init_db()

    tomorrow  = predict_tomorrow_absences()
    at_risk   = predict_at_risk_students(threshold=75, days=30)
    dropout   = calculate_dropout_risk()

    print("\n── Prediction Summary ──")
    print(f"   Likely absent tomorrow : {len(tomorrow)}")
    print(f"   At-risk students       : {len(at_risk)}")
    high_risk = [d for d in dropout if d["risk_label"] == "High Risk"]
    print(f"   High dropout risk      : {len(high_risk)}")

    show_all_alerts()

    print("\n✅ All predictions complete. Alerts saved to DB.")
    print("=" * 55)

if __name__ == "__main__":
    run_all_predictions()