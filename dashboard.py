from flask import Flask, render_template, redirect
from datetime import datetime
from database import get_connection, init_db
from ai_agent import run_full_analysis
from alerts import run_all_predictions

app = Flask(__name__)

def get_summary():
    conn      = get_connection()
    today     = datetime.now().strftime("%Y-%m-%d")

    total     = conn.execute("SELECT COUNT(*) as c FROM students").fetchone()["c"]
    present   = conn.execute(
        "SELECT COUNT(*) as c FROM attendance WHERE date=?", (today,)
    ).fetchone()["c"]

    total_days = conn.execute(
        "SELECT COUNT(DISTINCT date) as c FROM attendance"
    ).fetchone()["c"] or 1

    students  = conn.execute("SELECT student_id FROM students").fetchall()
    pcts      = []
    for s in students:
        sid = s["student_id"]
        p   = conn.execute(
            "SELECT COUNT(*) as c FROM attendance WHERE student_id=?", (sid,)
        ).fetchone()["c"]
        pcts.append(round(p / total_days * 100, 1))

    avg_pct = round(sum(pcts) / len(pcts), 1) if pcts else 0
    conn.close()

    return {
        "total"        : total,
        "present_today": present,
        "absent_today" : total - present,
        "avg_pct"      : avg_pct
    }

def get_student_stats():
    conn       = get_connection()
    students   = conn.execute("SELECT * FROM students").fetchall()
    total_days = conn.execute(
        "SELECT COUNT(DISTINCT date) as c FROM attendance"
    ).fetchone()["c"] or 1

    results = []
    for s in students:
        sid     = s["student_id"]
        present = conn.execute(
            "SELECT COUNT(*) as c FROM attendance WHERE student_id=?", (sid,)
        ).fetchone()["c"]
        pct = round(present / total_days * 100, 1)
        results.append({
            "name"      : s["name"],
            "student_id": sid,
            "present"   : present,
            "total_days": total_days,
            "percentage": pct
        })
    conn.close()
    return results

def get_daily_data(days=7):
    conn = get_connection()
    rows = conn.execute("""
        SELECT date, COUNT(DISTINCT student_id) as count
        FROM attendance
        WHERE date >= date('now', ?)
        GROUP BY date ORDER BY date
    """, (f"-{days} days",)).fetchall()
    conn.close()
    return [{"date": r["date"], "count": r["count"]} for r in rows]

def get_student_chart_data():
    conn       = get_connection()
    students   = conn.execute("SELECT * FROM students").fetchall()
    total_days = conn.execute(
        "SELECT COUNT(DISTINCT date) as c FROM attendance"
    ).fetchone()["c"] or 1
    results = []
    for s in students:
        p = conn.execute(
            "SELECT COUNT(*) as c FROM attendance WHERE student_id=?",
            (s["student_id"],)
        ).fetchone()["c"]
        results.append({
            "name": s["name"],
            "pct" : round(p / total_days * 100, 1)
        })
    conn.close()
    return results

def get_alerts():
    conn   = get_connection()
    alerts = conn.execute("""
        SELECT * FROM alerts ORDER BY created_at DESC LIMIT 15
    """).fetchall()
    conn.close()
    return [dict(a) for a in alerts]

@app.route("/")
def index():
    init_db()
    return render_template("index.html",
        now          = datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        summary      = get_summary(),
        students     = get_student_stats(),
        daily_data   = get_daily_data(days=7),
        student_data = get_student_chart_data(),
        heat_data    = get_daily_data(days=30),
        alerts       = get_alerts()
    )

@app.route("/run_analysis")
def run_analysis():
    run_full_analysis()
    run_all_predictions()
    return redirect("/")

@app.route("/export_pdf")
def export_pdf():
    from generate_report import generate_pdf
    path = generate_pdf()
    return f"PDF saved to: {path} — check your project folder!"

if __name__ == "__main__":
    init_db()
    print("\n✅ Dashboard running at: http://localhost:5000")
    print("   Press Ctrl+C to stop.\n")
    app.run(debug=True)