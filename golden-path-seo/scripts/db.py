"""
Golden Path SEO - Database Module
SQLite-backed client, project, report, and task management.
All local. Zero cost. Zero servers.
"""

import sqlite3
import json
import os
import sys
from datetime import datetime, timezone

# Allow import from customer-tools shared utilities
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'customer-tools', 'scripts'))
from sanitize_email import sanitize_email  # noqa: E402
from pathlib import Path

DB_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DB_DIR / "goldenpath.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    business_name TEXT NOT NULL,
    slug          TEXT NOT NULL UNIQUE,
    contact_name  TEXT,
    email         TEXT,
    phone         TEXT,
    address       TEXT,
    city          TEXT,
    state         TEXT,
    zip           TEXT,
    website       TEXT,
    gbp_url       TEXT,
    industry      TEXT,
    niche         TEXT,
    status        TEXT DEFAULT 'lead' CHECK(status IN ('lead','active','paused','churned')),
    signed_date   TEXT,
    monthly_fee   REAL DEFAULT 0,
    source        TEXT,
    notes         TEXT,
    created_at    TEXT DEFAULT (datetime('now')),
    updated_at    TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS contacts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    role        TEXT,
    email       TEXT,
    phone       TEXT,
    is_primary  INTEGER DEFAULT 0,
    notes       TEXT,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS projects (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    description TEXT,
    status      TEXT DEFAULT 'planned' CHECK(status IN ('planned','in_progress','completed','paused')),
    start_date  TEXT,
    end_date    TEXT,
    fee         REAL DEFAULT 0,
    notes       TEXT,
    created_at  TEXT DEFAULT (datetime('now')),
    updated_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS reports (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER REFERENCES clients(id) ON DELETE SET NULL,
    project_id  INTEGER REFERENCES projects(id) ON DELETE SET NULL,
    title       TEXT NOT NULL,
    report_type TEXT CHECK(report_type IN ('seo_audit','ranking','competitor','gbp','website','monthly','custom')),
    file_path   TEXT,
    summary     TEXT,
    report_date TEXT DEFAULT (date('now')),
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER REFERENCES clients(id) ON DELETE CASCADE,
    project_id  INTEGER REFERENCES projects(id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    description TEXT,
    status      TEXT DEFAULT 'todo' CHECK(status IN ('todo','in_progress','done','blocked')),
    priority    TEXT DEFAULT 'medium' CHECK(priority IN ('low','medium','high','urgent')),
    due_date    TEXT,
    completed_at TEXT,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS activity (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER REFERENCES clients(id) ON DELETE CASCADE,
    action      TEXT NOT NULL,
    details     TEXT,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_clients_status ON clients(status);
CREATE INDEX IF NOT EXISTS idx_projects_client ON projects(client_id);
CREATE INDEX IF NOT EXISTS idx_reports_client ON reports(client_id);
CREATE INDEX IF NOT EXISTS idx_tasks_client ON tasks(client_id);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_activity_client ON activity(client_id);
"""


def get_db() -> sqlite3.Connection:
    """Get a database connection with row factory and WAL mode."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init():
    """Initialize the database schema."""
    conn = get_db()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    print(f"[OK] Database initialized at {DB_PATH}")


# ── Clients ──────────────────────────────────────────────

def add_client(business_name: str, slug: str = None, **kwargs) -> int:
    """Add a client. slug auto-generated from business_name if not provided."""
    conn = get_db()
    slug = slug or business_name.lower().replace(" ", "-").replace("'", "")
    allowed = {"contact_name","email","phone","address","city","state","zip",
               "website","gbp_url","industry","niche","status","signed_date",
               "monthly_fee","source","notes"}
    fields = {"business_name": business_name, "slug": slug}
    fields.update({k: v for k, v in kwargs.items() if k in allowed})
    columns = ", ".join(fields.keys())
    placeholders = ", ".join("?" for _ in fields)
    cur = conn.execute(f"INSERT INTO clients ({columns}) VALUES ({placeholders})", list(fields.values()))
    conn.commit()
    client_id = cur.lastrowid
    _log_activity(conn, client_id, "client_created", f"Added client: {business_name}")
    conn.close()
    return client_id


def get_client(client_id: int = None, slug: str = None):
    """Get a client by id or slug. Returns dict or None."""
    conn = get_db()
    if client_id:
        row = conn.execute("SELECT * FROM clients WHERE id=?", (client_id,)).fetchone()
    elif slug:
        row = conn.execute("SELECT * FROM clients WHERE slug=?", (slug,)).fetchone()
    else:
        conn.close()
        return None
    conn.close()
    return dict(row) if row else None


def list_clients(status: str = None, search: str = None) -> list:
    """List clients, optionally filtered by status or name search."""
    conn = get_db()
    query = "SELECT * FROM clients WHERE 1=1"
    params = []
    if status:
        query += " AND status=?"
        params.append(status)
    if search:
        query += " AND (business_name LIKE ? OR contact_name LIKE ? OR city LIKE ?)"
        params.extend([f"%{search}%"] * 3)
    query += " ORDER BY business_name"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_client(client_id: int, **kwargs):
    """Update client fields. Returns True if updated."""
    allowed = {"business_name","contact_name","email","phone","address","city","state",
               "zip","website","gbp_url","industry","niche","status","signed_date",
               "monthly_fee","source","notes"}
    fields = {k: v for k, v in kwargs.items() if k in allowed}
    if not fields:
        return False
    fields["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    sets = ", ".join(f"{k}=?" for k in fields)
    conn.execute(f"UPDATE clients SET {sets} WHERE id=?", list(fields.values()) + [client_id])
    conn.commit()
    _log_activity(conn, client_id, "client_updated", f"Updated: {kwargs}")
    conn.close()
    return True


# ── Contacts ─────────────────────────────────────────────

def add_contact(client_id: int, name: str, **kwargs) -> int:
    conn = get_db()
    allowed = {"role","email","phone","is_primary","notes"}
    fields = {"client_id": client_id, "name": name}
    # Sanitize email before saving
    if 'email' in kwargs:
        kwargs['email'] = sanitize_email(kwargs['email'])
    fields.update({k: v for k, v in kwargs.items() if k in allowed})
    columns = ", ".join(fields.keys())
    placeholders = ", ".join("?" for _ in fields)
    cur = conn.execute(f"INSERT INTO contacts ({columns}) VALUES ({placeholders})", list(fields.values()))
    conn.commit()
    cid = cur.lastrowid
    _log_activity(conn, client_id, "contact_added", f"Added contact: {name}")
    conn.close()
    return cid


def get_contacts(client_id: int) -> list:
    conn = get_db()
    rows = conn.execute("SELECT * FROM contacts WHERE client_id=? ORDER BY is_primary DESC, name", (client_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Projects ─────────────────────────────────────────────

def add_project(client_id: int, name: str, **kwargs) -> int:
    conn = get_db()
    allowed = {"description","status","start_date","end_date","fee","notes"}
    fields = {"client_id": client_id, "name": name}
    fields.update({k: v for k, v in kwargs.items() if k in allowed})
    columns = ", ".join(fields.keys())
    placeholders = ", ".join("?" for _ in fields)
    cur = conn.execute(f"INSERT INTO projects ({columns}) VALUES ({placeholders})", list(fields.values()))
    conn.commit()
    pid = cur.lastrowid
    _log_activity(conn, client_id, "project_created", f"Added project: {name}")
    conn.close()
    return pid


def get_projects(client_id: int = None, status: str = None) -> list:
    conn = get_db()
    query = "SELECT p.*, c.business_name FROM projects p JOIN clients c ON p.client_id=c.id WHERE 1=1"
    params = []
    if client_id:
        query += " AND p.client_id=?"
        params.append(client_id)
    if status:
        query += " AND p.status=?"
        params.append(status)
    query += " ORDER BY p.created_at DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_project(project_id: int, **kwargs):
    allowed = {"name","description","status","start_date","end_date","fee","notes"}
    fields = {k: v for k, v in kwargs.items() if k in allowed}
    if not fields:
        return False
    fields["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    sets = ", ".join(f"{k}=?" for k in fields)
    conn.execute(f"UPDATE projects SET {sets} WHERE id=?", list(fields.values()) + [project_id])
    conn.commit()
    conn.close()
    return True


# ── Reports ──────────────────────────────────────────────

def add_report(client_id: int, title: str, report_type: str = "custom", **kwargs) -> int:
    conn = get_db()
    allowed = {"project_id","file_path","summary","report_date"}
    fields = {"client_id": client_id, "title": title, "report_type": report_type}
    fields.update({k: v for k, v in kwargs.items() if k in allowed})
    columns = ", ".join(fields.keys())
    placeholders = ", ".join("?" for _ in fields)
    cur = conn.execute(f"INSERT INTO reports ({columns}) VALUES ({placeholders})", list(fields.values()))
    conn.commit()
    rid = cur.lastrowid
    _log_activity(conn, client_id, "report_added", f"Added report: {title}")
    conn.close()
    return rid


def get_reports(client_id: int = None, report_type: str = None) -> list:
    conn = get_db()
    query = "SELECT r.*, c.business_name FROM reports r LEFT JOIN clients c ON r.client_id=c.id WHERE 1=1"
    params = []
    if client_id:
        query += " AND r.client_id=?"
        params.append(client_id)
    if report_type:
        query += " AND r.report_type=?"
        params.append(report_type)
    query += " ORDER BY r.report_date DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Tasks ────────────────────────────────────────────────

def add_task(client_id: int, title: str, **kwargs) -> int:
    conn = get_db()
    allowed = {"project_id","description","status","priority","due_date"}
    fields = {"client_id": client_id, "title": title}
    fields.update({k: v for k, v in kwargs.items() if k in allowed})
    columns = ", ".join(fields.keys())
    placeholders = ", ".join("?" for _ in fields)
    cur = conn.execute(f"INSERT INTO tasks ({columns}) VALUES ({placeholders})", list(fields.values()))
    conn.commit()
    tid = cur.lastrowid
    _log_activity(conn, client_id, "task_added", f"Added task: {title}")
    conn.close()
    return tid


def get_tasks(client_id: int = None, status: str = None) -> list:
    conn = get_db()
    query = "SELECT t.*, c.business_name FROM tasks t JOIN clients c ON t.client_id=c.id WHERE 1=1"
    params = []
    if client_id:
        query += " AND t.client_id=?"
        params.append(client_id)
    if status:
        query += " AND t.status=?"
        params.append(status)
    query += " ORDER BY t.priority DESC, t.due_date ASC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def complete_task(task_id: int):
    conn = get_db()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE tasks SET status='done', completed_at=? WHERE id=?", (now, task_id))
    conn.commit()
    conn.close()


# ── Activity Log ─────────────────────────────────────────

def _log_activity(conn, client_id: int, action: str, details: str = None):
    conn.execute("INSERT INTO activity (client_id, action, details) VALUES (?,?,?)",
                 (client_id, action, details))
    conn.commit()


def get_activity(client_id: int = None, limit: int = 20) -> list:
    conn = get_db()
    if client_id:
        rows = conn.execute(
            "SELECT a.*, c.business_name FROM activity a JOIN clients c ON a.client_id=c.id "
            "WHERE a.client_id=? ORDER BY a.created_at DESC LIMIT ?",
            (client_id, limit)).fetchall()
    else:
        rows = conn.execute(
            "SELECT a.*, c.business_name FROM activity a JOIN clients c ON a.client_id=c.id "
            "ORDER BY a.created_at DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Stats ────────────────────────────────────────────────

def stats() -> dict:
    conn = get_db()
    return {
        "total_clients": conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0],
        "active_clients": conn.execute("SELECT COUNT(*) FROM clients WHERE status='active'").fetchone()[0],
        "leads": conn.execute("SELECT COUNT(*) FROM clients WHERE status='lead'").fetchone()[0],
        "open_tasks": conn.execute("SELECT COUNT(*) FROM tasks WHERE status IN ('todo','in_progress')").fetchone()[0],
        "total_reports": conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0],
        "active_projects": conn.execute("SELECT COUNT(*) FROM projects WHERE status='in_progress'").fetchone()[0],
    }


# ── CLI helper ───────────────────────────────────────────

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "init":
        init()
    elif len(sys.argv) > 1 and sys.argv[1] == "stats":
        init()
        for k, v in stats().items():
            print(f"  {k}: {v}")
    elif len(sys.argv) > 1 and sys.argv[1] == "clients":
        init()
        for c in list_clients():
            print(f"  [{c['status']}] {c['business_name']} ({c['city'] or 'N/A'}) — {c['website'] or 'no site'}")
    else:
        init()
        print("Golden Path SEO DB ready.")
        print("Usage: python db.py [init|stats|clients]")
