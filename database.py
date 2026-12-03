import sqlite3
import hashlib
import os
from pathlib import Path
from datetime import datetime
import pandas as pd

DB_PATH = Path(__file__).resolve().parent / "sampah.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def hash_password(password, salt=None):
    if salt is None:
        salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"),
        bytes.fromhex(salt), 200_000
    ).hex()
    return salt, digest

def verify_password(password, salt, expected_hash):
    _, actual_hash = hash_password(password, salt)
    return actual_hash == expected_hash

def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin', 'petugas')),
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bins (
                id TEXT PRIMARY KEY,
                location TEXT NOT NULL,
                waste_type TEXT NOT NULL,
                capacity INTEGER NOT NULL DEFAULT 0 CHECK(capacity BETWEEN 0 AND 100),
                updated_at TEXT NOT NULL,
                transport_status TEXT NOT NULL DEFAULT 'Normal'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                schedule_date TEXT NOT NULL,
                schedule_time TEXT NOT NULL,
                location TEXT NOT NULL,
                officer TEXT,
                notes TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS waste_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                waste_type TEXT NOT NULL,
                quantity REAL NOT NULL,
                location TEXT NOT NULL,
                notes TEXT,
                recorded_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            salt, digest = hash_password("admin123")
            conn.execute(
                """INSERT INTO users(username, salt, password_hash, role, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                ("admin", salt, digest, "admin", datetime.now().isoformat(timespec="seconds"))
            )

        bin_count = conn.execute("SELECT COUNT(*) FROM bins").fetchone()[0]
        if bin_count == 0:
            now = datetime.now().strftime("%H:%M WIB")
            seed_bins = [
                ("TS-01", "Taman Kota - Gerbang Utara", "Anorganik", 92, now, "Menunggu"),
                ("TS-02", "Pasar Blok A - Area Kantin", "Organik", 85, now, "Menunggu"),
                ("TS-03", "Jl. Merdeka No. 12", "Campuran", 64, now, "Normal"),
                ("TS-04", "Halte Sekolah Negeri 2", "Anorganik", 35, now, "Normal")
            ]
            conn.executemany(
                """INSERT INTO bins(id, location, waste_type, capacity, updated_at, transport_status)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                seed_bins
            )

def authenticate_user(username, password):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT username, salt, password_hash, role FROM users WHERE username = ?",
            (username,)
        ).fetchone()
    if row and verify_password(password, row["salt"], row["password_hash"]):
        return {"username": row["username"], "role": row["role"]}
    return None

def get_bins():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id AS 'ID', location AS 'Lokasi', waste_type AS 'Jenis',
                   capacity AS 'Kapasitas (%)', updated_at AS 'Terakhir Update',
                   transport_status AS 'Status Pengangkutan'
            FROM bins ORDER BY id
        """).fetchall()
    return pd.DataFrame([dict(r) for r in rows])

def add_bin(bin_id, location, waste_type, capacity):
    try:
        with get_connection() as conn:
            conn.execute("""
                INSERT INTO bins(id, location, waste_type, capacity, updated_at, transport_status)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (bin_id, location, waste_type, capacity,
                  datetime.now().strftime("%H:%M WIB"),
                  "Menunggu" if capacity >= 80 else "Normal"))
        return True
    except sqlite3.IntegrityError:
        return False

def update_bin(bin_id, location, waste_type, capacity):
    status = "Menunggu" if capacity >= 80 else "Normal"
    with get_connection() as conn:
        conn.execute("""
            UPDATE bins SET location=?, waste_type=?, capacity=?,
            updated_at=?, transport_status=? WHERE id=?
        """, (location, waste_type, capacity,
              datetime.now().strftime("%H:%M WIB"), status, bin_id))

def delete_bin(bin_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM bins WHERE id=?", (bin_id,))

def mark_collected(bin_id):
    with get_connection() as conn:
        conn.execute("""
            UPDATE bins SET capacity=0, updated_at=?, transport_status='Sudah Diangkut'
            WHERE id=?
        """, (datetime.now().strftime("%H:%M WIB"), bin_id))

def get_dashboard_stats():
    bins = get_bins()
    if bins.empty:
        return {"total": 0, "full": 0, "almost": 0, "safe": 0}
    capacity = bins["Kapasitas (%)"]
    return {
        "total": len(bins),
        "full": int((capacity >= 80).sum()),
        "almost": int(((capacity >= 65) & (capacity < 80)).sum()),
        "safe": int((capacity < 65).sum())
    }

def get_schedules():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id AS 'ID', schedule_date AS 'Tanggal',
                   schedule_time AS 'Jam', location AS 'Lokasi',
                   officer AS 'Petugas', notes AS 'Keterangan'
            FROM schedules ORDER BY schedule_date, schedule_time
        """).fetchall()
    return pd.DataFrame([dict(r) for r in rows])

def add_schedule(schedule_date, schedule_time, location, officer, notes):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO schedules(schedule_date, schedule_time, location, officer, notes)
            VALUES (?, ?, ?, ?, ?)
        """, (schedule_date, schedule_time, location, officer, notes))

def delete_schedule(schedule_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM schedules WHERE id=?", (schedule_id,))

def get_waste_logs():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id AS 'ID', waste_type AS 'Jenis Sampah',
                   quantity AS 'Jumlah (kg)', location AS 'Lokasi',
                   notes AS 'Keterangan', recorded_by AS 'Dicatat Oleh',
                   created_at AS 'Waktu'
            FROM waste_logs ORDER BY id DESC
        """).fetchall()
    return pd.DataFrame([dict(r) for r in rows])

def add_waste_log(waste_type, quantity, location, notes, recorded_by):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO waste_logs(waste_type, quantity, location, notes, recorded_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (waste_type, quantity, location, notes, recorded_by,
              datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

def add_user(username, password, role):
    salt, digest = hash_password(password)
    try:
        with get_connection() as conn:
            conn.execute("""
                INSERT INTO users(username, salt, password_hash, role, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (username, salt, digest, role,
                  datetime.now().isoformat(timespec="seconds")))
        return True
    except sqlite3.IntegrityError:
        return False

def get_users():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT username AS 'Username', role AS 'Peran',
                   created_at AS 'Dibuat'
            FROM users ORDER BY username
        """).fetchall()
    return pd.DataFrame([dict(r) for r in rows])
