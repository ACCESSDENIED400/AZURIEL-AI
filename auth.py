import hashlib
import secrets
import re
import json
from database import get_connection, DB


def init_auth_db():
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            created_at TEXT DEFAULT (datetime('now')),
            last_login TEXT
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            expires_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS login_attempts (
            id TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            ip_address TEXT,
            success INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
    """)
    conn.commit()

    # Ensure default settings exist
    conn.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('registration_enabled', 'true')")
    conn.commit()

    # Create superadmin if not exists
    existing = conn.execute("SELECT id FROM users WHERE username = ?", ("mjzamora1998",)).fetchone()
    if not existing:
        salt = secrets.token_hex(32)
        password_hash = hash_password("s@dm1n@1998!", salt)
        conn.execute(
            "INSERT INTO users (id, username, password_hash, salt, role) VALUES (?, ?, ?, ?, ?)",
            (DB.new_id(), "mjzamora1998", password_hash, salt, "superadmin")
        )
        conn.commit()
        print("[AUTH] SuperAdmin account created: mjzamora1998")

    # Cleanup old login attempts on startup
    cleanup_old_attempts(conn)

    conn.close()


def cleanup_old_attempts(conn=None):
    """Delete login_attempts older than 24 hours."""
    should_close = False
    if conn is None:
        conn = get_connection()
        should_close = True
    conn.execute("DELETE FROM login_attempts WHERE created_at < datetime('now', '-24 hours')")
    conn.commit()
    if should_close:
        conn.close()


def is_account_locked(username):
    """Check if account is locked due to 5+ failed attempts in last 30 minutes."""
    conn = get_connection()
    row = conn.execute(
        """SELECT COUNT(*) FROM login_attempts
           WHERE username = ? AND success = 0 AND created_at > datetime('now', '-30 minutes')""",
        (username,)
    ).fetchone()
    conn.close()
    return row[0] >= 5


def is_rate_limited(ip_address):
    """Check if IP is rate limited due to 10+ attempts in last 1 minute."""
    if not ip_address:
        return False
    conn = get_connection()
    row = conn.execute(
        """SELECT COUNT(*) FROM login_attempts
           WHERE ip_address = ? AND created_at > datetime('now', '-1 minute')""",
        (ip_address,)
    ).fetchone()
    conn.close()
    return row[0] >= 10


def log_login_attempt(username, ip_address, success):
    """Log a login attempt to the login_attempts table."""
    conn = get_connection()
    conn.execute(
        "INSERT INTO login_attempts (id, username, ip_address, success) VALUES (?, ?, ?, ?)",
        (DB.new_id(), username, ip_address, 1 if success else 0)
    )
    conn.commit()
    conn.close()


def is_registration_open():
    """Check if registration is enabled in settings."""
    conn = get_connection()
    row = conn.execute("SELECT value FROM settings WHERE key = 'registration_enabled'").fetchone()
    conn.close()
    if row:
        return row[0] == 'true'
    return True


def validate_password_strength(password):
    """Validate password meets strength requirements. Returns error message or None."""
    if len(password) < 8:
        return "Password must be at least 8 characters"
    if not re.search(r'[A-Z]', password):
        return "Password must contain at least 1 uppercase letter"
    if not re.search(r'[0-9]', password):
        return "Password must contain at least 1 number"
    if not re.search(r'[!@#$%^&*]', password):
        return "Password must contain at least 1 special character (!@#$%^&*)"
    return None


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        'sha256', password.encode('utf-8'),
        salt.encode('utf-8'), 100000
    ).hex()


def register_user(username, password):
    # Check if registration is enabled
    if not is_registration_open():
        return {"success": False, "error": "Registration is currently disabled by admin"}

    if len(username) < 3:
        return {"success": False, "error": "Username must be at least 3 characters"}

    # Password strength validation
    password_error = validate_password_strength(password)
    if password_error:
        return {"success": False, "error": password_error}

    conn = get_connection()
    existing = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
    if existing:
        conn.close()
        return {"success": False, "error": "Username already exists"}

    user_id = DB.new_id()
    salt = secrets.token_hex(32)
    password_hash = hash_password(password, salt)

    conn.execute(
        "INSERT INTO users (id, username, password_hash, salt, role) VALUES (?, ?, ?, ?, ?)",
        (user_id, username, password_hash, salt, "user")
    )
    conn.commit()

    token = create_session(user_id, conn)
    conn.close()

    return {
        "success": True,
        "user": {"id": user_id, "username": username, "role": "user"},
        "token": token
    }


def login_user(username, password, ip_address=None):
    # Check account lockout
    if is_account_locked(username):
        return {"success": False, "error": "Account locked. Try again in 30 minutes."}

    # Check rate limiting
    if is_rate_limited(ip_address):
        return {"success": False, "error": "Too many attempts. Please wait."}

    conn = get_connection()
    user = conn.execute(
        "SELECT id, username, password_hash, salt, role FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    if not user:
        conn.close()
        log_login_attempt(username, ip_address, False)
        return {"success": False, "error": "Invalid username or password"}

    password_hash = hash_password(password, user[3])
    if password_hash != user[2]:
        conn.close()
        log_login_attempt(username, ip_address, False)
        return {"success": False, "error": "Invalid username or password"}

    # Update last login
    conn.execute("UPDATE users SET last_login = datetime('now') WHERE id = ?", (user[0],))
    conn.commit()

    token = create_session(user[0], conn)
    conn.close()

    log_login_attempt(username, ip_address, True)

    return {
        "success": True,
        "user": {"id": user[0], "username": user[1], "role": user[4]},
        "token": token
    }


def create_session(user_id, conn):
    token = secrets.token_hex(32)
    conn.execute(
        "INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, datetime('now', '+30 days'))",
        (token, user_id)
    )
    conn.commit()
    return token


def validate_token(token):
    if not token:
        return None
    conn = get_connection()
    session = conn.execute(
        """SELECT s.user_id, u.username, u.role FROM sessions s
           JOIN users u ON s.user_id = u.id
           WHERE s.token = ? AND s.expires_at > datetime('now')""",
        (token,)
    ).fetchone()
    conn.close()
    if session:
        return {"id": session[0], "username": session[1], "role": session[2]}
    return None


def get_all_users():
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, username, role, created_at, last_login FROM users ORDER BY created_at"
    ).fetchall()
    conn.close()
    return [
        {"id": r[0], "username": r[1], "role": r[2], "created_at": r[3], "last_login": r[4]}
        for r in rows
    ]
