import json
import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.getenv("DATA_DIR", "data")) / "anushka.db"

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=30)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("CREATE TABLE IF NOT EXISTS dataset (id INTEGER PRIMARY KEY CHECK (id=1), training TEXT NOT NULL, heldout TEXT NOT NULL, profile TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, role TEXT NOT NULL, text TEXT NOT NULL)")
    db.commit()
    return db

def load_dataset():
    with connect() as db:
        row = db.execute("SELECT training, profile FROM dataset WHERE id=1").fetchone()
    if not row:
        return None
    return json.loads(row["training"]), json.loads(row["profile"])

def history():
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT role, text FROM messages ORDER BY id")]

def save_exchange(user, replies):
    with connect() as db:
        db.execute("INSERT INTO messages(role,text) VALUES('user',?)", (user,))
        db.executemany("INSERT INTO messages(role,text) VALUES('assistant',?)", [(reply,) for reply in replies])

def clear_history():
    with connect() as db:
        db.execute("DELETE FROM messages")
