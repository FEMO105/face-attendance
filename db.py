"""طبقة قاعدة البيانات (SQLite). بنخزّن الـ embeddings فقط، مش الصور."""
import sqlite3
from datetime import datetime

import numpy as np

from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT UNIQUE NOT NULL,
    name        TEXT NOT NULL,
    consent_ref TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS embeddings (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    vec        BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    started_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attendance (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    ts         TEXT NOT NULL,
    score      REAL NOT NULL,
    UNIQUE(session_id, student_id)
);
"""


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with connect() as c:
        c.executescript(SCHEMA)


# ---------- الطلاب ----------
def add_student(code, name, consent_ref):
    with connect() as c:
        cur = c.execute(
            "INSERT INTO students(code, name, consent_ref, created_at) VALUES (?,?,?,?)",
            (code, name, consent_ref, _now()),
        )
        return cur.lastrowid


def add_embeddings(student_id, embeddings):
    with connect() as c:
        c.executemany(
            "INSERT INTO embeddings(student_id, vec) VALUES (?,?)",
            [(student_id, np.asarray(e, dtype=np.float32).tobytes()) for e in embeddings],
        )


def delete_student(code):
    """سحب الموافقة: بيمسح الطالب وكل embeddings وسجلات حضوره."""
    with connect() as c:
        cur = c.execute("DELETE FROM students WHERE code=?", (code,))
        return cur.rowcount > 0


def list_students():
    with connect() as c:
        return c.execute("SELECT id, code, name, consent_ref, created_at FROM students ORDER BY code").fetchall()


def load_gallery():
    """بيرجع (codes, names, matrix) - متوسط embeddings كل طالب بعد الـ normalize."""
    with connect() as c:
        rows = c.execute(
            "SELECT s.code, s.name, e.vec FROM embeddings e JOIN students s ON s.id=e.student_id ORDER BY s.code"
        ).fetchall()
    grouped = {}
    for r in rows:
        grouped.setdefault((r["code"], r["name"]), []).append(np.frombuffer(r["vec"], dtype=np.float32))
    codes, names, vecs = [], [], []
    for (code, name), arr in grouped.items():
        mean = np.mean(arr, axis=0)
        mean /= np.linalg.norm(mean) + 1e-9
        codes.append(code)
        names.append(name)
        vecs.append(mean)
    matrix = np.vstack(vecs).astype(np.float32) if vecs else np.zeros((0, 512), dtype=np.float32)
    return codes, names, matrix


# ---------- المحاضرات والحضور ----------
def create_session(name):
    with connect() as c:
        return c.execute("INSERT INTO sessions(name, started_at) VALUES (?,?)", (name, _now())).lastrowid


def list_sessions():
    with connect() as c:
        return c.execute("SELECT id, name, started_at FROM sessions ORDER BY id DESC").fetchall()


def mark_attendance(session_id, student_id, score):
    """بيرجع True لو اتسجل لأول مرة في المحاضرة، False لو متسجل قبل كده (من غير تكرار)."""
    with connect() as c:
        cur = c.execute(
            "INSERT OR IGNORE INTO attendance(session_id, student_id, ts, score) VALUES (?,?,?,?)",
            (session_id, student_id, _now(), float(score)),
        )
        return cur.rowcount == 1


def session_status(session_id):
    """كل الطلاب مع وقت الحضور (None = غايب)."""
    with connect() as c:
        return c.execute(
            """SELECT s.code, s.name, a.ts, a.score
               FROM students s
               LEFT JOIN attendance a ON a.student_id = s.id AND a.session_id = ?
               ORDER BY s.code""",
            (session_id,),
        ).fetchall()


def absence_report():
    with connect() as c:
        total = c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        rows = c.execute(
            """SELECT s.code, s.name, COUNT(a.id) AS attended
               FROM students s LEFT JOIN attendance a ON a.student_id = s.id
               GROUP BY s.id ORDER BY s.code"""
        ).fetchall()
    out = []
    for r in rows:
        absent = total - r["attended"]
        rate = round(100.0 * absent / total, 1) if total else 0.0
        out.append(
            {"code": r["code"], "name": r["name"], "sessions": total,
             "attended": r["attended"], "absent": absent, "absence_rate": rate}
        )
    return out
