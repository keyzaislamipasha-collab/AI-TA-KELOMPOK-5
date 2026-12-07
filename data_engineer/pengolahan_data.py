import csv
from pathlib import Path

from pseudonimisasi import pseudonim

folder_data = Path(__file__).resolve().parent.parent / "data"


def baca(nama):
    with open(folder_data / nama, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def tulis(nama, baris, kolom):
    with open(folder_data / nama, "w", encoding="utf-8", newline="") as f:
        penulis = csv.DictWriter(f, fieldnames=kolom)
        penulis.writeheader()
        penulis.writerows(baris)


def bersihkan_spasi(baris):
    return [{k: (v or "").strip() for k, v in b.items()} for b in baris]


# ---------- 1. KATALOG ----------
katalog = bersihkan_spasi(baca("katalog_buku.csv"))
awal_katalog = len(katalog)

# buang baris yang kolom pentingnya kosong
katalog = [b for b in katalog if b["id_buku"] and b["judul"] and b["deskripsi"]]

# buang id_buku duplikat (ambil yang pertama)
sudah = set()
katalog_bersih = []
for b in katalog:
    if b["id_buku"] not in sudah:
        sudah.add(b["id_buku"])
        katalog_bersih.append(b)

# ---------- 2. RIWAYAT PINJAM ----------
riwayat = bersihkan_spasi(baca("riwayat_pinjam.csv"))
awal_riwayat = len(riwayat)

# buang baris kosong
riwayat = [r for r in riwayat if r["id_mhs"] and r["id_buku"]]

# buang baris yang persis sama
sudah = set()
tanpa_duplikat = []
for r in riwayat:
    kunci = (r["id_mhs"], r["urutan"], r["id_buku"])
    if kunci not in sudah:
        sudah.add(kunci)
        tanpa_duplikat.append(r)

# buang peminjaman buku yang tidak ada di katalog
id_katalog = {b["id_buku"] for b in katalog_bersih}
riwayat_valid = [r for r in tanpa_duplikat if r["id_buku"] in id_katalog]

# ---------- 3. PSEUDONIMISASI ----------
for r in riwayat_valid:
    r["id_mhs"] = pseudonim(r["id_mhs"])

riwayat_valid.sort(key=lambda r: (r["id_mhs"], int(r["urutan"])))

# ---------- 4. SIMPAN ----------
tulis("katalog_bersih.csv", katalog_bersih,
      ["id_buku", "topik", "judul", "deskripsi"])
tulis("riwayat_bersih.csv", riwayat_valid,
      ["id_mhs", "urutan", "id_buku", "topik_favorit"])

# ---------- 5. LAPORAN ----------
print("=== HASIL PEMBERSIHAN ===")
print(f"Katalog : {awal_katalog} -> {len(katalog_bersih)} baris")
print(f"Riwayat : {awal_riwayat} -> {len(riwayat_valid)} baris")
print(f"Mahasiswa unik (setelah pseudonimisasi): {len({r['id_mhs'] for r in riwayat_valid})}")
print("File: data/katalog_bersih.csv dan data/riwayat_bersih.csv")