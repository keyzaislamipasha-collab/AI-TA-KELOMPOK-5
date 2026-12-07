
import random
import csv
from pathlib import Path

# Menentukan lokasi folder data
folder_data = Path(__file__).resolve().parent.parent / "data"
folder_data.mkdir(parents=True, exist_ok=True)

# Mengatur random agar hasil dataset konsisten
rng = random.Random(5)


# Daftar topik buku
TOPIK = {
    'kecerdasan buatan': 'machine learning jaringan syaraf klasifikasi prediksi',
    'basis data': 'sql relasional query normalisasi indeks transaksi',
    'jaringan komputer': 'protokol tcp ip routing switching keamanan jaringan',
    'pemrograman web': 'html css javascript framework backend api',
    'rekayasa perangkat lunak': 'kebutuhan desain uml pengujian agile proyek',
    'keamanan siber': 'kriptografi serangan malware enkripsi audit keamanan',
    'grafika multimedia': 'citra animasi rendering video desain visual',
    'matematika komputasi': 'statistika aljabar linear probabilitas kalkulus numerik'
}

LEVEL = ['pengantar', 'dasar', 'praktis', 'lanjut', 'terapan']

# ==============================
# 1. MEMBUAT KATALOG BUKU
# ==============================

buku = []


for topik, kata in TOPIK.items():
    for i in range(15):
        k = rng.sample(kata.split(), 3)

        buku.append({
            'id_buku': f'B{len(buku) + 1:03d}',
            'topik': topik,
            'judul': f'{topik.title()} {rng.choice(LEVEL).title()} Jilid {i+1}',
            'deskripsi': f'buku {topik} membahas {" ".join(k)} untuk mahasiswa'
        })

katalog = buku

# ==============================
# 2. MEMBUAT RIWAYAT PEMINJAMAN
# ==============================

riwayat = []

for u in range(40):
    favorit = rng.sample(list(TOPIK), 2)

    for urutan in range(8):
        topik = (
            rng.choice(favorit)
            if rng.random() < 0.8
            else rng.choice(list(TOPIK))
        )

        buku_topik = [buku for buku in katalog if buku['topik'] == topik]
        b = rng.choice(buku_topik)

        riwayat.append({
            'id_mhs': f'M{u + 1:02d}',
            'urutan': urutan,
            'id_buku': b['id_buku'],
            'topik_favorit': '|'.join(favorit)
        })

unik = set()
riwayat_unik = []
for transaksi in riwayat:
    kunci = (transaksi['id_mhs'], transaksi['id_buku'])
    if kunci not in unik:
        unik.add(kunci)
        riwayat_unik.append(transaksi)
riwayat = riwayat_unik

# ==============================
# 3. MENYIMPAN DATASET KE CSV
# ==============================

file_katalog = folder_data / 'katalog_buku.csv'
file_riwayat = folder_data / 'riwayat_pinjam.csv'

with file_katalog.open('w', newline='', encoding='utf-8') as file:
    writer = csv.DictWriter(file, fieldnames=katalog[0].keys())
    writer.writeheader()
    writer.writerows(katalog)

with file_riwayat.open('w', newline='', encoding='utf-8') as file:
    writer = csv.DictWriter(file, fieldnames=riwayat[0].keys())
    writer.writeheader()
    writer.writerows(riwayat)

# ==============================
# 4. MENAMPILKAN HASIL
# ==============================

print("DATASET BERHASIL DIBUAT")
print("========================")

print("Jumlah buku:", len(katalog))
print("Jumlah transaksi:", len(riwayat))
print("Jumlah mahasiswa:", len({transaksi['id_mhs'] for transaksi in riwayat}))
print("Jumlah topik:", len({buku['topik'] for buku in katalog}))

print("\nFile yang dihasilkan:")
print(file_katalog)
print(file_riwayat)

print("\nContoh katalog buku:")
print(katalog[:5])

print("\nContoh riwayat peminjaman:")
print(riwayat[:5])
