
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "log.db"


def buat_database():
    """Membuat tabel log rekomendasi jika belum tersedia."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS log_rekomendasi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_mhs TEXT,
                jenis_rekomendasi TEXT NOT NULL,
                waktu TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def simpan_log(id_mhs, jenis_rekomendasi):
    """Menyimpan aktivitas pengguna ke database."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO log_rekomendasi
            (id_mhs, jenis_rekomendasi)
            VALUES (?, ?)
        """, (id_mhs or "", jenis_rekomendasi))


def ambil_log(limit=20):
    """Mengambil riwayat aktivitas terbaru."""
    with sqlite3.connect(DB_PATH) as conn:
        data = conn.execute("""
            SELECT id, id_mhs, jenis_rekomendasi, waktu
            FROM log_rekomendasi
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return data


if __name__ == "__main__":
    buat_database()
    print("Database berhasil disiapkan.")
