from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import inch
import sqlite3
from datetime import datetime


def generate_pdf():
    # Output path
    filename = f"attendance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    doc = SimpleDocTemplate(filename, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()

    # Title
    elements.append(Paragraph("AI Attendance System Report", styles['Title']))
    elements.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
    elements.append(Spacer(1, 0.3 * inch))

    # Fetch data from DB
    conn = sqlite3.connect("attendance_system.db")
    cursor = conn.cursor()

    # Student attendance summary
    cursor.execute("""
        SELECT s.name, s.student_id,
               SUM(CASE WHEN a.status='present' THEN 1 ELSE 0 END) as present,
               COUNT(a.id) as total,
               ROUND(100.0 * SUM(CASE WHEN a.status='present' THEN 1 ELSE 0 END) / COUNT(a.id), 1) as pct
        FROM students s
        LEFT JOIN attendance a ON s.id = a.student_id
        GROUP BY s.id
    """)
    rows = cursor.fetchall()
    conn.close()

    # Table header
    table_data = [["Name", "Student ID", "Present", "Total Days", "Percentage", "Status"]]

    for row in rows:
        name, sid, present, total, pct = row
        pct = pct or 0
        if pct >= 75:
            status = "Good"
        elif pct >= 50:
            status = "At Risk"
        else:
            status = "Critical"
        table_data.append([name, sid, present, total, f"{pct}%", status])

    # Build table
    table = Table(table_data, colWidths=[1.8*inch, 1.2*inch, 0.9*inch, 1*inch, 1*inch, 1*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a2e')),
        ('TEXTCOLOR',  (0, 0), (-1, 0), colors.white),
        ('FONTNAME',   (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE',   (0, 0), (-1, 0), 11),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
        ('GRID',       (0, 0), (-1, -1), 0.5, colors.HexColor('#dddddd')),
        ('FONTSIZE',   (0, 1), (-1, -1), 10),
        ('ALIGN',      (2, 1), (-1, -1), 'CENTER'),
    ]))

    elements.append(Paragraph("Student Attendance Summary", styles['Heading2']))
    elements.append(Spacer(1, 0.1 * inch))
    elements.append(table)

    doc.build(elements)
    return filename