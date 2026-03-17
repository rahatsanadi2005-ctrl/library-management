"""Attendance module - QR-based attendance with camera, mark and list."""
from datetime import date
from modules.auth import get_db_connection


def mark_attendance(app, student_id, marked_by_user_id):
    """Mark attendance for student_id for today. Returns (success, message)."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        today = date.today().isoformat()
        cur.execute(
            'SELECT id FROM attendance WHERE student_id = ? AND date = ?',
            (student_id, today)
        )
        if cur.fetchone():
            return False, 'Attendance already marked for today.'
        cur.execute(
            'SELECT id FROM students WHERE id = ?',
            (student_id,)
        )
        if not cur.fetchone():
            return False, 'Invalid student ID.'
        cur.execute(
            'INSERT INTO attendance (student_id, date, marked_by) VALUES (?, ?, ?)',
            (student_id, today, marked_by_user_id)
        )
        conn.commit()
        return True, 'Attendance marked successfully.'
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()


def get_attendance_list(app, filter_date=None):
    """Get attendance records. filter_date: YYYY-MM-DD or None for all."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        if filter_date:
            cur.execute('''
                SELECT a.id, a.student_id, a.date, a.marked_by,
                       s.name, s.roll_no, s.department, s.year
                FROM attendance a
                JOIN students s ON s.id = a.student_id
                WHERE a.date = ?
                ORDER BY a.date DESC, s.roll_no
            ''', (filter_date,))
        else:
            cur.execute('''
                SELECT a.id, a.student_id, a.date, a.marked_by,
                       s.name, s.roll_no, s.department, s.year
                FROM attendance a
                JOIN students s ON s.id = a.student_id
                ORDER BY a.date DESC, s.roll_no
                LIMIT 500
            ''')
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_student_attendance_stats(app, student_id):
    """Get attendance count and total days for a student (for analytics)."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute(
            'SELECT COUNT(*) FROM attendance WHERE student_id = ?',
            (student_id,)
        )
        present = cur.fetchone()[0]
        cur.execute(
            'SELECT COUNT(DISTINCT date) FROM attendance'
        )
        total_days = cur.fetchone()[0]
        if total_days == 0:
            return 0, 0, 0.0
        pct = (present / total_days) * 100
        return present, total_days, round(pct, 2)
    finally:
        conn.close()
