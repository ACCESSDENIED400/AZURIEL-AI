import hashlib
import secrets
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
    """)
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

    conn.close()


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        'sha256', password.encode('utf-8'),
        salt.encode('utf-8'), 100000
    ).hex()


def register_user(username, password):
    if len(username) < 3:
        return {"success": False, "error": "Username must be at least 3 characters"}
    if len(password) < 6:
        return {"success": False, "error": "Password must be at least 6 characters"}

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


def login_user(username, password):
    conn = get_connection()
    user = conn.execute(
        "SELECT id, username, password_hash, salt, role FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    if not user:
        conn.close()
        return {"success": False, "error": "Invalid username or password"}

    password_hash = hash_password(password, user[3])
    if password_hash != user[2]:
        conn.close()
        return {"success": False, "error": "Invalid username or password"}

    # Update last login
    conn.execute("UPDATE users SET last_login = datetime('now') WHERE id = ?", (user[0],))
    conn.commit()

    token = create_session(user[0], conn)
    conn.close()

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
