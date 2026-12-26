"""Penyimpanan riwayat tanya-jawab (SQLite)."""
import sqlite3
from datetime import datetime

import pandas as pd

DB_PATH = "riwayat.db"


# ---------------- Database (riwayat) ----------------
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS riwayat (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dokumen TEXT, pertanyaan TEXT, jawaban TEXT,
            sumber TEXT, skor REAL, waktu TEXT)"""
    )
    return conn


def simpan_riwayat(dokumen, pertanyaan, jawaban, sumber, skor):
    conn = db()
    conn.execute(
        "INSERT INTO riwayat (dokumen, pertanyaan, jawaban, sumber, skor, waktu) VALUES (?,?,?,?,?,?)",
        (dokumen, pertanyaan, jawaban, sumber, float(skor), datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()


def baca_riwayat():
    conn = db()
    df = pd.read_sql_query("SELECT * FROM riwayat ORDER BY id DESC", conn)
    conn.close()
    return df


def hapus_riwayat():
    conn = db()
    conn.execute("DELETE FROM riwayat")
    conn.commit()
    conn.close()
