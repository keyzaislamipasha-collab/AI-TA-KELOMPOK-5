import csv
import random
from collections import Counter
from pathlib import Path

folder_data = Path(__file__).resolve().parent.parent / "data"
rng = random.Random(5)  # seed tetap, hasil selalu sama

# Kata umum yang bukan kata kunci topik
KATA_UMUM = {"buku", "membahas", "untuk", "mahasiswa", "yang", "dan", "dengan"}

# Kata tambahan sesuai tingkat buku (diambil dari judul)
TINGKAT = {
    "Dasar":     ["konsep dasar", "pengenalan", "prinsip utama"],
    "Pengantar": ["pengantar", "gambaran umum", "istilah penting"],
    "Praktis":   ["praktik", "latihan", "studi kasus"],
    "Lanjut":    ["topik lanjutan", "analisis mendalam", "teknik lanjut"],
    "Terapan":   ["penerapan", "proyek nyata", "implementasi"],
}


def baca(nama):
    with open(folder_data / nama, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


katalog = baca("katalog_bersih.csv")

# 1. Kumpulkan kata kunci per topik dari deskripsi lama
kata_topik = {}
for b in katalog:
    kata_topik.setdefault(b["topik"], Counter())
    topik_kata = set(b["topik"].split())
    for k in b["deskripsi"].split():
        if k not in KATA_UMUM and k not in topik_kata:
            kata_topik[b["topik"]][k] += 1

kosakata = {t: sorted(c) for t, c in kata_topik.items()}
semua_topik = sorted(kosakata)

# 2. Buat deskripsi baru
for b in katalog:
    topik = b["topik"]
    kata = kosakata[topik]

    pilihan = rng.sample(kata, min(len(kata), rng.randint(3, 5)))

    # tingkat buku dari judul
    tingkat = next((t for t in TINGKAT if t in b["judul"].split()), "Dasar")
    tambahan = rng.choice(TINGKAT[tingkat])

    # satu kata dari topik lain (tumpang tindih wajar)
    lain = rng.choice([t for t in semua_topik if t != topik])
    kata_lain = rng.choice(kosakata[lain])

    b["deskripsi"] = (
        f"buku {topik} membahas {' '.join(pilihan)} "
        f"dengan fokus {tambahan} "
        f"serta sedikit kaitan dengan {kata_lain}"
    )

# 3. Simpan (menimpa katalog_bersih.csv)
with open(folder_data / "katalog_bersih.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id_buku", "topik", "judul", "deskripsi"])
    w.writeheader()
    w.writerows(katalog)

# 4. Laporan
unik = len({b["deskripsi"] for b in katalog})
print("=== DESKRIPSI DIPERKAYA ===")
print(f"Jumlah buku           : {len(katalog)}")
print(f"Deskripsi unik        : {unik}")
print("Contoh deskripsi:")
for b in katalog[:3]:
    print(f"  {b['id_buku']} | {b['judul']}\n    {b['deskripsi']}")