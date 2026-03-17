"""Library module - books, issue, return, fines."""
from datetime import date, timedelta
from modules.auth import get_db_connection

DUE_DAYS = 14
FINE_PER_DAY = 5


def add_book(app, title, author, isbn, quantity):
    """Add or update book quantity."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT id, quantity FROM books WHERE isbn = ?', (isbn,))
        row = cur.fetchone()
        if row:
            new_qty = row[1] + (quantity or 0)
            cur.execute('UPDATE books SET title = ?, author = ?, quantity = ? WHERE id = ?',
                        (title, author, new_qty, row[0]))
        else:
            cur.execute(
                'INSERT INTO books (title, author, isbn, quantity) VALUES (?, ?, ?, ?)',
                (title, author, isbn, quantity or 1)
            )
        conn.commit()
        return True, None
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()


def update_book_quantity(app, book_id, quantity):
    """Update book quantity by id."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('UPDATE books SET quantity = ? WHERE id = ?', (quantity, book_id))
        conn.commit()
        return cur.rowcount > 0
    except Exception:
        conn.rollback()
        return False
    finally:
        conn.close()


def get_books(app):
    """List all books."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT id, title, author, isbn, quantity FROM books ORDER BY title')
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def issue_book(app, book_id, user_id, issued_to_role='student', issued_to_id=None):
    """Issue book. issued_to_id: student_id or faculty user_id for 'student' or 'faculty'."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT id, quantity, title FROM books WHERE id = ?', (book_id,))
        row = cur.fetchone()
        if not row:
            return False, 'Book not found'
        if row[1] <= 0:
            return False, 'No copies available'
        due = (date.today() + timedelta(days=DUE_DAYS)).isoformat()
        cur.execute('''
            INSERT INTO issued_books (book_id, user_id, issued_to_role, issued_to_id, issue_date, due_date, returned)
            VALUES (?, ?, ?, ?, date("now"), ?, 0)
        ''', (book_id, user_id, issued_to_role, issued_to_id or user_id))
        cur.execute('UPDATE books SET quantity = quantity - 1 WHERE id = ?', (book_id,))
        conn.commit()
        return True, 'Book issued. Due: ' + due
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()


def return_book(app, issue_id, user_id):
    """Return book, calculate fine, update stock."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('''
            SELECT id, book_id, due_date, issued_to_id FROM issued_books
            WHERE id = ? AND returned = 0
        ''', (issue_id,))
        row = cur.fetchone()
        if not row:
            return False, 'Invalid or already returned'
        due = date.fromisoformat(row[2])
        today = date.today()
        days_over = (today - due).days
        fine = max(0, days_over) * FINE_PER_DAY
        cur.execute('UPDATE issued_books SET returned = 1, return_date = date("now"), fine_paid = ? WHERE id = ?',
                    (fine, issue_id))
        cur.execute('UPDATE books SET quantity = quantity + 1 WHERE id = ?', (row[1],))
        conn.commit()
        return True, fine
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()


def get_issued_for_student(app, student_id):
    """Get issued books for a student (by student_id)."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('''
            SELECT ib.id, ib.issue_date, ib.due_date, ib.returned, ib.fine_paid,
                   b.title, b.author
            FROM issued_books ib
            JOIN books b ON b.id = ib.book_id
            WHERE ib.issued_to_role = 'student' AND ib.issued_to_id = ? AND ib.returned = 0
            ORDER BY ib.due_date
        ''', (student_id,))
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def get_issued_all(app):
    """Get all current issues for admin/faculty."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('''
            SELECT ib.id, ib.issue_date, ib.due_date, ib.returned, ib.issued_to_role, ib.issued_to_id,
                   b.title, b.author, b.id as book_id
            FROM issued_books ib
            JOIN books b ON b.id = ib.book_id
            WHERE ib.returned = 0
            ORDER BY ib.due_date
        ''')
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def compute_fine(due_date_str):
    """Compute fine for due_date (YYYY-MM-DD)."""
    due = date.fromisoformat(due_date_str)
    days_over = (date.today() - due).days
    return max(0, days_over) * FINE_PER_DAY
