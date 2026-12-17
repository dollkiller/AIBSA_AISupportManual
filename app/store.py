"""SQLiteに承認済み手順の全版と、参照した版を含む個人メモを保存する。"""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples" / "samples.json"


@contextmanager
def connect(path):
    con = sqlite3.connect(path, timeout=5)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def init_db(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS rules(
                id TEXT, version INTEGER, text TEXT NOT NULL,
                PRIMARY KEY(id,version));
            CREATE VIEW IF NOT EXISTS current_rules AS
                SELECT r.* FROM rules r JOIN
                (SELECT id,max(version) AS version FROM rules GROUP BY id)
                USING(id,version);
            CREATE TABLE IF NOT EXISTS notes(
                id INTEGER PRIMARY KEY, diary TEXT NOT NULL,
                rule TEXT NOT NULL, version INTEGER NOT NULL,
                created TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(rule,version) REFERENCES rules(id,version));
            CREATE TABLE IF NOT EXISTS drafts(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                diary TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS documents(
                id INTEGER PRIMARY KEY, sha TEXT NOT NULL UNIQUE, edition TEXT,
                created TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS sources(
                doc INTEGER REFERENCES documents(id), rule TEXT, page INTEGER NOT NULL,
                body TEXT NOT NULL, base INTEGER NOT NULL, linked INTEGER,
                PRIMARY KEY(doc,rule), FOREIGN KEY(rule,linked) REFERENCES rules(id,version));
        """)
        rows = json.loads(SAMPLES.read_text(encoding="utf-8"))["manual"]
        db.executemany("INSERT OR IGNORE INTO rules VALUES (:id,1,:text)", rows)


def current(db):
    return [dict(r) for r in db.execute("SELECT * FROM current_rules ORDER BY id")]


def list_notes(db):
    return [dict(r) for r in db.execute("""
        SELECT n.*, old.text AS original, c.text, c.version AS latest
        FROM notes n JOIN rules old ON n.rule=old.id AND n.version=old.version
        JOIN current_rules c ON n.rule=c.id ORDER BY n.id DESC
    """)]
