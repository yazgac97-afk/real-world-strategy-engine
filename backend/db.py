"""SQLite persistence (stdlib)."""
import json
import os
import sqlite3
import threading
import time

DATA_DIR = os.environ.get("RWSE_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "engine.db")
_lock = threading.RLock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS books(id INTEGER PRIMARY KEY, title TEXT, author TEXT, evidence_type TEXT,
  filename TEXT, words INTEGER, added_at REAL);
CREATE TABLE IF NOT EXISTS chapters(id INTEGER PRIMARY KEY, book_id INTEGER, idx INTEGER, title TEXT, words INTEGER,
  extracted INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY, book_id INTEGER, chapter_id INTEGER, idx INTEGER, text TEXT);
CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, scenario_id TEXT, scenario TEXT, npc TEXT, beliefs TEXT,
  transcript TEXT, tree TEXT, status TEXT, outcome TEXT, analysis TEXT, scores TEXT, daily_date TEXT, slot TEXT,
  lang TEXT, started_at REAL, ended_at REAL);
CREATE TABLE IF NOT EXISTS npc_memory(npc_key TEXT PRIMARY KEY, data TEXT);
CREATE TABLE IF NOT EXISTS daily(date TEXT, slot TEXT, scenario TEXT, session_id TEXT, PRIMARY KEY(date, slot));
CREATE TABLE IF NOT EXISTS concepts(id TEXT PRIMARY KEY, data TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS adviser(id INTEGER PRIMARY KEY, role TEXT, content TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
"""


def conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


_c = conn()
_c.executescript(SCHEMA)
_c.commit()


def q(sql, args=(), one=False):
    with _lock:
        cur = _c.execute(sql, args)
        rows = [dict(r) for r in cur.fetchall()]
    return (rows[0] if rows else None) if one else rows


def x(sql, args=()):
    with _lock:
        cur = _c.execute(sql, args)
        _c.commit()
        return cur.lastrowid


def xmany(sql, rows):
    with _lock:
        _c.executemany(sql, rows)
        _c.commit()


J = json.dumps


def L(s, default=None):
    if s is None:
        return default
    try:
        return json.loads(s)
    except Exception:
        return default


def now():
    return time.time()


def get_setting(k, default=None):
    r = q("SELECT value FROM settings WHERE key=?", (k,), one=True)
    return L(r["value"], default) if r else default


def set_setting(k, v):
    x("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, J(v)))
