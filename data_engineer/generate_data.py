# Menjalankan pembuat dataset sintetis (buat_dataset.py)
import runpy
from pathlib import Path

skrip = Path(__file__).resolve().parent / "buat_dataset.py"
runpy.run_path(str(skrip), run_name="__main__")
print("Selesai: katalog_buku.csv dan riwayat_pinjam.csv ada di folder data/")