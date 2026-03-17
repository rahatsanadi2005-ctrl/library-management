"""Authentication module - login, register, session, role-based access."""
import functools
from flask import session, redirect, url_for, flash, request
from werkzeug.security import generate_password_hash, check_password_hash


def get_db_connection(app):
    """Get database connection from app."""
    import sqlite3
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn


def login_required(f):
    """Decorator: require logged-in user."""
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function


def role_required(*allowed_roles):
    """Decorator: require user to have one of the allowed roles."""
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('login', next=request.url))
            user_role = session.get('role')
            if user_role not in allowed_roles:
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def hash_password(password):
    """Hash password using werkzeug."""
    return generate_password_hash(password, method='pbkdf2:sha256')


def check_password(password_hash, password):
    """Verify password against hash."""
    return check_password_hash(password_hash, password)


def register_student(app, email, password, name, roll_no, department, year):
    """Register a new student. Returns (success, message)."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT id FROM users WHERE email = ?', (email,))
        if cur.fetchone():
            return False, 'Email already registered.'
        hashed = hash_password(password)
        cur.execute(
            'INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)',
            (email, hashed, 'student')
        )
        user_id = cur.lastrowid
        cur.execute(
            'INSERT INTO students (user_id, name, roll_no, department, year) VALUES (?, ?, ?, ?, ?)',
            (user_id, name, roll_no, department, year)
        )
        conn.commit()
        return True, 'Registration successful. Please log in.'
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()


def authenticate_user(app, email, password):
    """Authenticate user. Returns (success, user_dict or None)."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute(
            'SELECT id, email, password_hash, role FROM users WHERE email = ?',
            (email,)
        )
        row = cur.fetchone()
        if not row:
            return False, None
        user_id, email_val, password_hash, role = row[0], row[1], row[2], row[3]
        if not check_password(password_hash, password):
            return False, None
        extra = {}
        if role == 'student':
            cur.execute('SELECT name, roll_no, department, year FROM students WHERE user_id = ?', (user_id,))
            s = cur.fetchone()
            if s:
                extra = {'name': s[0], 'roll_no': s[1], 'department': s[2], 'year': s[3]}
        elif role == 'faculty':
            cur.execute('SELECT name, department FROM faculty WHERE user_id = ?', (user_id,))
            f = cur.fetchone()
            if f:
                extra = {'name': f[0], 'department': f[1]}
        elif role == 'admin':
            cur.execute('SELECT name FROM users WHERE id = ?', (user_id,))
            a = cur.fetchone()
            if a:
                extra = {'name': a[0] or 'Admin'}
        return True, {'id': user_id, 'email': email_val, 'role': role, **extra}
    finally:
        conn.close()
