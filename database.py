import sqlite3
import os
import uuid
import json
from datetime import datetime
from config import Config


def get_connection():
    db_path = Config.TURSO_DB_URL.replace('file:', '') if Config.TURSO_DB_URL.startswith('file:') else 'data/app.db'
    os.makedirs(os.path.dirname(db_path) if os.path.dirname(db_path) else 'data', exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            user_id TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            conversation_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            agent_used TEXT,
            tools_used TEXT,
            tokens_used INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            user_id TEXT,
            description TEXT,
            path TEXT NOT NULL,
            tech_stack TEXT,
            status TEXT DEFAULT 'created',
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS project_files (
            id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            file_path TEXT NOT NULL,
            content TEXT,
            language TEXT,
            size_bytes INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS memory (
            id TEXT PRIMARY KEY,
            type TEXT NOT NULL,
            user_id TEXT,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            importance REAL DEFAULT 0.5,
            access_count INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS agent_logs (
            id TEXT PRIMARY KEY,
            agent_name TEXT NOT NULL,
            action TEXT NOT NULL,
            input TEXT,
            output TEXT,
            status TEXT DEFAULT 'success',
            duration_ms INTEGER,
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS downloads (
            id TEXT PRIMARY KEY,
            url TEXT NOT NULL,
            save_path TEXT NOT NULL,
            file_name TEXT,
            size_bytes INTEGER,
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT (datetime('now'))
        );
    """)
    conn.commit()
    conn.close()


class DB:
    @staticmethod
    def new_id():
        return str(uuid.uuid4())

    # --- Conversations ---
    @staticmethod
    def create_conversation(title="New Chat", user_id=None):
        conn = get_connection()
        cid = DB.new_id()
        conn.execute(
            "INSERT INTO conversations (id, title, user_id) VALUES (?, ?, ?)",
            (cid, title, user_id)
        )
        conn.commit()
        conn.close()
        return cid

    @staticmethod
    def get_conversations(user_id=None):
        conn = get_connection()
        if user_id:
            rows = conn.execute(
                "SELECT id, title, created_at, updated_at FROM conversations WHERE user_id = ? ORDER BY updated_at DESC",
                (user_id,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, title, created_at, updated_at FROM conversations ORDER BY updated_at DESC"
            ).fetchall()
        conn.close()
        return [{"id": r[0], "title": r[1], "created_at": r[2], "updated_at": r[3]} for r in rows]

    @staticmethod
    def get_conversation(cid):
        conn = get_connection()
        conv = conn.execute(
            "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?", (cid,)
        ).fetchone()
        if not conv:
            conn.close()
            return None
        messages = conn.execute(
            "SELECT id, role, content, agent_used, tools_used, created_at FROM messages WHERE conversation_id = ? ORDER BY created_at",
            (cid,)
        ).fetchall()
        conn.close()
        return {
            "id": conv[0], "title": conv[1], "created_at": conv[2], "updated_at": conv[3],
            "messages": [
                {"id": m[0], "role": m[1], "content": m[2], "agent_used": m[3],
                 "tools_used": json.loads(m[4]) if m[4] else [], "created_at": m[5]}
                for m in messages
            ]
        }

    @staticmethod
    def delete_conversation(cid):
        conn = get_connection()
        conn.execute("DELETE FROM messages WHERE conversation_id = ?", (cid,))
        conn.execute("DELETE FROM conversations WHERE id = ?", (cid,))
        conn.commit()
        conn.close()

    @staticmethod
    def update_conversation_title(cid, title):
        conn = get_connection()
        conn.execute(
            "UPDATE conversations SET title = ?, updated_at = datetime('now') WHERE id = ?",
            (title, cid)
        )
        conn.commit()
        conn.close()

    # --- Messages ---
    @staticmethod
    def add_message(conversation_id, role, content, agent_used=None, tools_used=None, tokens_used=0):
        conn = get_connection()
        mid = DB.new_id()
        conn.execute(
            "INSERT INTO messages (id, conversation_id, role, content, agent_used, tools_used, tokens_used) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (mid, conversation_id, role, content, agent_used, json.dumps(tools_used or []), tokens_used)
        )
        conn.execute(
            "UPDATE conversations SET updated_at = datetime('now') WHERE id = ?",
            (conversation_id,)
        )
        conn.commit()
        conn.close()
        return mid

    # --- Projects ---
    @staticmethod
    def create_project(name, description="", path="", tech_stack=None, user_id=None):
        conn = get_connection()
        pid = DB.new_id()
        conn.execute(
            "INSERT INTO projects (id, name, user_id, description, path, tech_stack) VALUES (?, ?, ?, ?, ?, ?)",
            (pid, name, user_id, description, path, json.dumps(tech_stack or []))
        )
        conn.commit()
        conn.close()
        return pid

    @staticmethod
    def get_projects(user_id=None):
        conn = get_connection()
        if user_id:
            rows = conn.execute(
                "SELECT id, name, description, tech_stack, status, created_at FROM projects WHERE user_id = ? ORDER BY created_at DESC",
                (user_id,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, name, description, tech_stack, status, created_at FROM projects ORDER BY created_at DESC"
            ).fetchall()
        conn.close()
        return [
            {"id": r[0], "name": r[1], "description": r[2],
             "tech_stack": json.loads(r[3]) if r[3] else [], "status": r[4], "created_at": r[5]}
            for r in rows
        ]

    @staticmethod
    def get_project(pid):
        conn = get_connection()
        proj = conn.execute(
            "SELECT id, name, description, path, tech_stack, status, created_at FROM projects WHERE id = ?", (pid,)
        ).fetchone()
        if not proj:
            conn.close()
            return None
        files = conn.execute(
            "SELECT id, file_path, content, language, size_bytes FROM project_files WHERE project_id = ?", (pid,)
        ).fetchall()
        conn.close()
        return {
            "id": proj[0], "name": proj[1], "description": proj[2], "path": proj[3],
            "tech_stack": json.loads(proj[4]) if proj[4] else [], "status": proj[5], "created_at": proj[6],
            "files": [
                {"id": f[0], "file_path": f[1], "content": f[2], "language": f[3], "size_bytes": f[4]}
                for f in files
            ]
        }

    @staticmethod
    def update_project_status(pid, status):
        conn = get_connection()
        conn.execute(
            "UPDATE projects SET status = ?, updated_at = datetime('now') WHERE id = ?",
            (status, pid)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def add_project_file(project_id, file_path, content, language="text"):
        conn = get_connection()
        fid = DB.new_id()
        conn.execute(
            "INSERT INTO project_files (id, project_id, file_path, content, language, size_bytes) VALUES (?, ?, ?, ?, ?, ?)",
            (fid, project_id, file_path, content, language, len(content.encode('utf-8')))
        )
        conn.commit()
        conn.close()
        return fid

    # --- Memory ---
    @staticmethod
    def save_memory(mem_type, key, value, importance=0.5, user_id=None):
        conn = get_connection()
        if user_id:
            existing = conn.execute(
                "SELECT id FROM memory WHERE key = ? AND type = ? AND user_id = ?", (key, mem_type, user_id)
            ).fetchone()
        else:
            existing = conn.execute(
                "SELECT id FROM memory WHERE key = ? AND type = ?", (key, mem_type)
            ).fetchone()
        if existing:
            conn.execute(
                "UPDATE memory SET value = ?, importance = ?, updated_at = datetime('now') WHERE id = ?",
                (value, importance, existing[0])
            )
        else:
            conn.execute(
                "INSERT INTO memory (id, type, user_id, key, value, importance) VALUES (?, ?, ?, ?, ?, ?)",
                (DB.new_id(), mem_type, user_id, key, value, importance)
            )
        conn.commit()
        conn.close()

    @staticmethod
    def get_memories(mem_type=None, user_id=None):
        conn = get_connection()
        conditions = []
        params = []
        if mem_type:
            conditions.append("type = ?")
            params.append(mem_type)
        if user_id:
            conditions.append("user_id = ?")
            params.append(user_id)
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        rows = conn.execute(
            f"SELECT id, type, key, value, importance, access_count, created_at FROM memory{where} ORDER BY importance DESC",
            params
        ).fetchall()
        conn.close()
        return [
            {"id": r[0], "type": r[1], "key": r[2], "value": r[3],
             "importance": r[4], "access_count": r[5], "created_at": r[6]}
            for r in rows
        ]

    @staticmethod
    def search_memory(query, user_id=None):
        conn = get_connection()
        if user_id:
            rows = conn.execute(
                "SELECT id, type, key, value, importance FROM memory WHERE (key LIKE ? OR value LIKE ?) AND user_id = ? ORDER BY importance DESC LIMIT 10",
                (f"%{query}%", f"%{query}%", user_id)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, type, key, value, importance FROM memory WHERE key LIKE ? OR value LIKE ? ORDER BY importance DESC LIMIT 10",
                (f"%{query}%", f"%{query}%")
            ).fetchall()
        conn.close()
        return [{"id": r[0], "type": r[1], "key": r[2], "value": r[3], "importance": r[4]} for r in rows]

    # --- Agent Logs ---
    @staticmethod
    def log_agent(agent_name, action, input_data="", output_data="", status="success", duration_ms=0):
        conn = get_connection()
        conn.execute(
            "INSERT INTO agent_logs (id, agent_name, action, input, output, status, duration_ms) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (DB.new_id(), agent_name, action, input_data, output_data, status, duration_ms)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def get_agent_logs(agent_name=None, limit=50):
        conn = get_connection()
        if agent_name:
            rows = conn.execute(
                "SELECT id, agent_name, action, input, output, status, duration_ms, created_at FROM agent_logs WHERE agent_name = ? ORDER BY created_at DESC LIMIT ?",
                (agent_name, limit)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, agent_name, action, input, output, status, duration_ms, created_at FROM agent_logs ORDER BY created_at DESC LIMIT ?",
                (limit,)
            ).fetchall()
        conn.close()
        return [
            {"id": r[0], "agent_name": r[1], "action": r[2], "input": r[3],
             "output": r[4], "status": r[5], "duration_ms": r[6], "created_at": r[7]}
            for r in rows
        ]
