"""Kartu 1: baseline buku terpopuler (juga berisi pemuat data yang dipakai file lain)."""
from pathlib import Path
import operator
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent            # folder utama repo
FILE_KATALOG = ROOT / 'data' / 'katalog_buku.csv'        # sesuaikan jika nama file berbeda
FILE_RIWAYAT = ROOT / 'data' / 'riwayat_pinjam.csv'


def muat_data():
    """Kolom wajib katalog: id_buku, judul, topik, deskripsi.
    Kolom wajib riwayat: id_mhs, urutan, id_buku, topik_favorit."""
    katalog = pd.read_csv(FILE_KATALOG, encoding='utf-8-sig')
    # dtype=str agar NIM tidak berubah jadi angka; utf-8-sig membuang BOM di header
    riwayat = pd.read_csv(FILE_RIWAYAT, encoding='utf-8-sig', dtype={'nim': str, 'id_mhs': str})
    # Versi dataset terbaru memakai kolom 'nim'; kode lain memakai nama 'id_mhs'
    if 'id_mhs' not in riwayat.columns and 'nim' in riwayat.columns:
        riwayat = riwayat.rename(columns={'nim': 'id_mhs'})
    riwayat = riwayat.sort_values(['id_mhs', 'urutan'])
    return katalog, riwayat


def hitung_popularitas(riwayat_latih):
    """Jumlah peminjaman tiap buku, urut dari terbanyak (seri diurut id_buku)."""
    if 'id_buku' not in riwayat_latih.columns:
        raise KeyError("Kolom riwayat wajib: id_buku")
    cnt = riwayat_latih.id_buku.value_counts().sort_index(kind='stable')
    return cnt.sort_values(ascending=False, kind='stable')


def rekomendasi_populer(histori, popularitas, k=5):
    """k buku terpopuler yang belum dipinjam mahasiswa."""
    try:
        k = operator.index(k)
    except TypeError:
        raise TypeError("k harus berupa bilangan bulat")
    if k <= 0:
        return []
    sudah_dipinjam = set() if histori is None else set(histori)
    return [
        b for b in popularitas.index
        if b not in sudah_dipinjam
    ][:k]


if __name__ == '__main__':
    katalog, riwayat = muat_data()
    pop = hitung_popularitas(riwayat)
    id_mhs = riwayat.id_mhs.iloc[0] if not riwayat.empty else ''
    histori = list(riwayat[riwayat.id_mhs == id_mhs].id_buku)
    print('Riwayat', id_mhs, ':', histori)
    print('Populer      :', rekomendasi_populer(histori, pop))
    print('10 buku terpopuler:')
    print(pop.head(10).to_string())