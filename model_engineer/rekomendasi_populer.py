"""Kartu 1: baseline buku terpopuler (juga berisi pemuat data yang dipakai file lain)."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent            # folder utama repo
FILE_KATALOG = ROOT / 'data' / 'katalog_buku.csv'        # sesuaikan jika nama file berbeda
FILE_RIWAYAT = ROOT / 'data' / 'riwayat_pinjam.csv'


def muat_data():
    """Kolom wajib katalog: id_buku, judul, topik, deskripsi.
    Kolom wajib riwayat: id_mhs, urutan, id_buku, topik_favorit."""
    katalog = pd.read_csv(FILE_KATALOG)
    riwayat = pd.read_csv(FILE_RIWAYAT)

    # Dataset lama menggunakan nama kolom 'nim'; aplikasi memakai 'id_mhs'.
    if 'id_mhs' not in riwayat.columns and 'nim' in riwayat.columns:
        riwayat = riwayat.rename(columns={'nim': 'id_mhs'})

    # Hilangkan spasi tak sengaja pada nama kolom.
    riwayat.columns = riwayat.columns.str.strip()
    katalog.columns = katalog.columns.str.strip()

    kolom_wajib = {'id_mhs', 'urutan', 'id_buku'}
    kolom_hilang = kolom_wajib - set(riwayat.columns)
    if kolom_hilang:
        raise ValueError(
            f"Kolom wajib tidak ditemukan di riwayat_pinjam.csv: {sorted(kolom_hilang)}. "
            f"Kolom tersedia: {list(riwayat.columns)}"
        )

    riwayat['id_mhs'] = riwayat['id_mhs'].astype(str).str.strip()
    riwayat['id_buku'] = riwayat['id_buku'].astype(str).str.strip()
    riwayat['urutan'] = pd.to_numeric(riwayat['urutan'], errors='raise')
    riwayat = riwayat.sort_values(['id_mhs', 'urutan']).reset_index(drop=True)
    return katalog, riwayat


def hitung_popularitas(riwayat_latih):
    """Jumlah peminjaman tiap buku, urut dari terbanyak (seri diurut id_buku)."""
    cnt = riwayat_latih.id_buku.value_counts().sort_index()
    return cnt.sort_values(ascending=False, kind='stable')


def rekomendasi_populer(histori, popularitas, k=5):
    """k buku terpopuler yang belum dipinjam mahasiswa."""
    return [b for b in popularitas.index if b not in histori][:k]


if __name__ == '__main__':
    katalog, riwayat = muat_data()
    pop = hitung_popularitas(riwayat)
    histori = list(riwayat[riwayat.id_mhs == 'M01'].id_buku)
    print('Riwayat M01 :', histori)
    print('Populer     :', rekomendasi_populer(histori, pop))
    print('10 buku terpopuler:')
    print(pop.head(10).to_string())