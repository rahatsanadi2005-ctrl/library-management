"""Analytics - marks, attendance %, risk prediction, Chart.js data."""
from modules.auth import get_db_connection
from modules.attendance import get_student_attendance_stats


def upsert_marks(app, student_id, subject, marks):
    """Insert or update marks for student, subject."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT id FROM marks WHERE student_id = ? AND subject = ?', (student_id, subject))
        row = cur.fetchone()
        if row:
            cur.execute('UPDATE marks SET marks = ? WHERE id = ?', (marks, row[0]))
        else:
            cur.execute('INSERT INTO marks (student_id, subject, marks) VALUES (?, ?, ?)', (student_id, subject, marks))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
    finally:
        conn.close()


def get_marks(app, student_id):
    """Get all marks for a student."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT subject, marks FROM marks WHERE student_id = ?', (student_id,))
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def get_student_risk_status(app, student_id):
    """At Risk if attendance < 75 or average marks < 40 else Safe."""
    present, total_days, pct = get_student_attendance_stats(app, student_id)
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT AVG(marks) FROM marks WHERE student_id = ?', (student_id,))
        row = cur.fetchone()
        avg_marks = row[0] if row and row[0] is not None else 0
        if pct < 75 or avg_marks < 40:
            status = 'At Risk'
        else:
            status = 'Safe'
        return {
            'attendance_percent': pct,
            'attendance_present': present,
            'attendance_total': total_days,
            'average_marks': round(avg_marks, 2),
            'status': status
        }
    finally:
        conn.close()


def get_all_students_risk(app):
    """List all students with risk status for admin."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT id, name, roll_no, department, year FROM students ORDER BY roll_no')
        students = [dict(r) for r in cur.fetchall()]
        result = []
        for s in students:
            risk = get_student_risk_status(app, s['id'])
            result.append({**s, **risk})
        return result
    finally:
        conn.close()


def get_attendance_chart_data(app):
    """Data for attendance trend (e.g. last 7 days or by date)."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('''
            SELECT date, COUNT(*) as count FROM attendance
            GROUP BY date ORDER BY date DESC LIMIT 14
        ''')
        rows = cur.fetchall()
        rows = list(reversed(rows))
        return {'labels': [r[0] for r in rows], 'data': [r[1] for r in rows]}
    finally:
        conn.close()


def get_marks_chart_data(app, student_id):
    """Subject-wise marks for a student."""
    marks = get_marks(app, student_id)
    return {'labels': [m['subject'] for m in marks], 'data': [m['marks'] for m in marks]}


def get_complaint_stats(app):
    """Count by priority and status for admin dashboard."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT priority, COUNT(*) FROM complaints GROUP BY priority')
        by_priority = dict(cur.fetchall())
        cur.execute('SELECT status, COUNT(*) FROM complaints GROUP BY status')
        by_status = dict(cur.fetchall())
        return {'by_priority': by_priority, 'by_status': by_status}
    finally:
        conn.close()


def get_asset_stats(app):
    """Count assets by status."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT status, COUNT(*) FROM assets GROUP BY status')
        return dict(cur.fetchall())
    finally:
        conn.close()
