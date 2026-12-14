"""Kartu 2: rekomendasi content-based dengan TF-IDF + cosine similarity."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
try:
    from .rekomendasi_populer import muat_data      # dipakai saat diimpor sebagai package (Flask)
except ImportError:
    from rekomendasi_populer import muat_data       # dipakai saat dijalankan langsung sebagai script


class ModelTFIDF:
    def __init__(self, katalog, ngram=(1, 1), w_judul=1):
        """ngram=(1,2) untuk bigram; w_judul=3 membuat judul 3x lebih berbobot."""
        self.ids = list(katalog.id_buku)
        self.idx = {b: i for i, b in enumerate(self.ids)}
        self.judul = dict(zip(katalog.id_buku, katalog.judul))
        teks = (katalog.judul + ' ') * w_judul + katalog.deskripsi
        self.M = TfidfVectorizer(ngram_range=ngram).fit_transform(teks)   # buku x kata
        self.S = cosine_similarity(self.M)                                # kemiripan antar buku

    def skor(self, histori, peluruhan=1.0):
        """Skor tiap buku = kemiripan dengan profil mahasiswa.
        peluruhan < 1 membuat peminjaman terbaru lebih berbobot (mis. 0.8)."""
        ii = [self.idx[b] for b in histori if b in self.idx]
        n = len(ii)
        w = np.array([peluruhan ** (n - 1 - j) for j in range(n)])
        w = w / w.sum()
        skor = w @ self.S[ii]
        skor[ii] = -1                      # jangan rekomendasikan buku yang sudah dipinjam
        return skor

    def rekomendasi(self, histori, k=5, peluruhan=1.0):
        if not [b for b in histori if b in self.idx]:
            return []                      # tanpa riwayat -> ditangani cold start (keberagaman.py)
        s = self.skor(histori, peluruhan)
        return [self.ids[i] for i in np.argsort(-s, kind='stable')[:k]]

    def alasan(self, histori, id_rek):
        """Buku riwayat yang paling mirip dengan buku yang direkomendasikan."""
        j = max(histori, key=lambda b: self.S[self.idx[b], self.idx[id_rek]])
        return f'Karena Anda meminjam "{self.judul[j]}"'

    def mirip(self, id_buku, k=5):
        i = self.idx[id_buku]
        s = self.S[i].copy(); s[i] = -1
        return [self.ids[j] for j in np.argsort(-s, kind='stable')[:k]]


if __name__ == '__main__':
    katalog, riwayat = muat_data()
    model = ModelTFIDF(katalog)
    histori = list(riwayat[riwayat.id_mhs == riwayat.id_mhs.iloc[0]].id_buku)
    topik = dict(zip(katalog.id_buku, katalog.topik))
    print('Riwayat contoh:', histori)
    for b in model.rekomendasi(histori):
        print(' ', b, '|', model.judul[b], '|', topik[b], '|', model.alasan(histori, b))