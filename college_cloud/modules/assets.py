"""Asset management - add, edit, assign, status (Available, In Use, Maintenance)."""
from modules.auth import get_db_connection


def add_asset(app, name, category, description):
    """Add asset with status Available."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('''
            INSERT INTO assets (name, category, description, status)
            VALUES (?, ?, ?, 'Available')
        ''', (name, category or 'General', description or ''))
        conn.commit()
        return True, cur.lastrowid
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()


def update_asset(app, asset_id, name, category, description, status):
    """Update asset details and/or status."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('''
            UPDATE assets SET name = ?, category = ?, description = ?, status = ?
            WHERE id = ?
        ''', (name, category, description, status, asset_id))
        conn.commit()
        return cur.rowcount > 0
    except Exception:
        conn.rollback()
        return False
    finally:
        conn.close()


def assign_asset(app, asset_id, faculty_user_id):
    """Assign asset to faculty. Fails if status != Available."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT id, status FROM assets WHERE id = ?', (asset_id,))
        row = cur.fetchone()
        if not row:
            return False, 'Asset not found'
        if row[1] != 'Available':
            return False, 'Asset is not available for assignment'
        cur.execute('''
            UPDATE assets SET status = 'In Use', assigned_to = ? WHERE id = ?
        ''', (faculty_user_id, asset_id))
        conn.commit()
        return True, None
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()


def unassign_asset(app, asset_id):
    """Unassign asset -> Available."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('UPDATE assets SET status = \'Available\', assigned_to = NULL WHERE id = ?', (asset_id,))
        conn.commit()
        return cur.rowcount > 0
    except Exception:
        conn.rollback()
        return False
    finally:
        conn.close()


def get_assets_admin(app):
    """List all assets for admin."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('''
            SELECT a.id, a.name, a.category, a.description, a.status, a.assigned_to,
                   u.email as assigned_email
            FROM assets a
            LEFT JOIN users u ON u.id = a.assigned_to
            ORDER BY a.name
        ''')
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def get_assets_faculty(app, faculty_user_id):
    """List assets assigned to faculty."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('''
            SELECT id, name, category, description, status
            FROM assets WHERE assigned_to = ?
            ORDER BY name
        ''', (faculty_user_id,))
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def get_available_assets(app):
    """List assets with status Available (for assignment dropdown)."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT id, name, category FROM assets WHERE status = \'Available\' ORDER BY name')
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def get_faculty_list(app):
    """List faculty (id = user_id) for assignment."""
    conn = get_db_connection(app)
    try:
        cur = conn.cursor()
        cur.execute('SELECT u.id, f.name, u.email FROM users u JOIN faculty f ON f.user_id = u.id WHERE u.role = \'faculty\' ORDER BY f.name')
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()
