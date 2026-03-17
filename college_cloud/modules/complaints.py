"""Complaint management - submit, classify priority, admin status updates."""
import re
from modules.auth import get_db_connection

HIGH_KEYWORDS = {'urgent', 'exam', 'harassment', 'violence', 'medical', 'security'}
MEDIUM_KEYWORDS = {'delay', 'issue', 'problem', 'library', 'attendance'}


def classify_priority(title, description):
    """Rule-based priority: HIGH, MEDIUM, LOW."""
    text = (title + ' ' + (description or '')).lower()
    words = set(re.findall(r'\w+', text))
    if words & HIGH_KEYWORDS:
        return 'HIGH'
    if words & MEDIUM_KEYWORDS:
        return 'MEDIUM'
    return 'LOW'


def create_complaint(app, student_id, title, description, category):
    """Create complaint with auto priority."""
    priority = classify_priority(title, description)
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('''
            INSERT INTO complaints (student_id, title, description, category, priority, status)
            VALUES (?, ?, ?, ?, ?, 'Pending')
        ''', (student_id, title, description or '', category or 'General', priority))
        conn.commit()
        return True, cur.lastrowid
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()


def get_complaints_student(app, student_id):
    """Get complaints for a student."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('''
            SELECT id, title, description, category, priority, status, created_at
            FROM complaints WHERE student_id = ?
            ORDER BY created_at DESC
        ''', (student_id,))
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def get_complaints_admin(app, sort_by='priority'):
    """Get all complaints for admin. sort_by: priority, date, status."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        order = {
            'priority': 'ORDER BY CASE priority WHEN "HIGH" THEN 1 WHEN "MEDIUM" THEN 2 ELSE 3 END, created_at DESC',
            'date': 'ORDER BY created_at DESC',
            'status': 'ORDER BY status, created_at DESC'
        }.get(sort_by, 'ORDER BY created_at DESC')
        cur.execute('''
            SELECT c.id, c.student_id, c.title, c.description, c.category, c.priority, c.status, c.created_at,
                   s.name, s.roll_no
            FROM complaints c
            JOIN students s ON s.id = c.student_id
            ''' + order)
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def update_complaint_status(app, complaint_id, status):
    """Update complaint status. status: Pending, In Progress, Resolved."""
    if status not in ('Pending', 'In Progress', 'Resolved'):
        return False, 'Invalid status'
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('UPDATE complaints SET status = ? WHERE id = ?', (status, complaint_id))
        conn.commit()
        return cur.rowcount > 0, None
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()
