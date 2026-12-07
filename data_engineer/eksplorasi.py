import csv
from collections import Counter
from pathlib import Path

data = Path(__file__).resolve().parent.parent / "data"

def baca(nama):
    with open(data / nama, encoding="utf-8") as f:
        return list(csv.DictReader(f))

katalog = baca("katalog_buku.csv")
riwayat = baca("riwayat_pinjam.csv")

print("=== KATALOG ===")
print("Jumlah buku   :", len(katalog))
print("Kolom         :", list(katalog[0].keys()))
print("Buku per topik:")
for topik, n in Counter(b["topik"] for b in katalog).most_common():
    print(f"  {topik}: {n}")
print("Deskripsi kosong:", sum(1 for b in katalog if not b["deskripsi"].strip()))
print("ID buku duplikat:", len(katalog) - len({b["id_buku"] for b in katalog}))

print("\n=== RIWAYAT PINJAM ===")
print("Jumlah baris      :", len(riwayat))
print("Jumlah mahasiswa  :", len({r["id_mhs"] for r in riwayat}))
pinjam_per_mhs = Counter(r["id_mhs"] for r in riwayat)
print("Rata-rata pinjam  :", round(len(riwayat) / len(pinjam_per_mhs), 1))

id_katalog = {b["id_buku"] for b in katalog}
tak_valid = [r for r in riwayat if r["id_buku"] not in id_katalog]
print("Buku tidak ada di katalog:", len(tak_valid))

print("\n10 buku paling sering dipinjam:")
for id_buku, n in Counter(r["id_buku"] for r in riwayat).most_common(10):
    print(f"  {id_buku}: {n}x")