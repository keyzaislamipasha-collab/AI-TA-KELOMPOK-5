"""Kartu 4: re-ranking keberagaman (kuota topik) dan cold start."""
from rekomendasi_populer import muat_data, hitung_popularitas
from rekomendasi_tfidf import ModelTFIDF
import numpy as np


class RekomenderBeragam:
    def __init__(self, katalog, riwayat_latih, maks_per_topik=3, peluruhan=1.0, **param_tfidf):
        self.model = ModelTFIDF(katalog, **param_tfidf)
        self.ids = self.model.ids
        self.idx = self.model.idx
        self.topik = list(katalog.topik)
        self.topik_buku = dict(zip(katalog.id_buku, katalog.topik))
        self.pop = hitung_popularitas(riwayat_latih)
        self.maks, self.peluruhan = maks_per_topik, peluruhan

    # ---- cold start: mahasiswa baru / personalisasi dimatikan ----
    def populer_beragam(self, k=5, kecuali=()):
        """Buku populer, satu per topik dulu agar beragam."""
        urut = [b for b in self.pop.index if b not in kecuali]
        hasil, dipakai = [], set()
        for b in urut:
            if self.topik_buku[b] not in dipakai:
                hasil.append(b); dipakai.add(self.topik_buku[b])
            if len(hasil) == k:
                return hasil
        return hasil + [b for b in urut if b not in hasil][:k - len(hasil)]

    # ---- re-ranking: slot dibagi proporsional ke topik di riwayat (metode D'Hondt) ----
    def _pilih_kuota(self, urut, histori, k):
        share = {}
        for b in histori:
            t = self.topik_buku[b]
            share[t] = share.get(t, 0) + 1
        antrian = {}
        for i in urut:                                   # urut: indeks buku dari skor tertinggi
            antrian.setdefault(self.topik[i], []).append(i)
        jatah, hasil = {}, []
        for _ in range(k):
            cand = [t for t in share if jatah.get(t, 0) < self.maks
                    and len(antrian.get(t, [])) > jatah.get(t, 0)]
            if not cand:
                break
            t = max(cand, key=lambda t: share[t] / (jatah.get(t, 0) + 1))
            hasil.append(antrian[t][jatah.get(t, 0)])
            jatah[t] = jatah.get(t, 0) + 1
        for i in urut:                                   # sisa slot: skor tertinggi, tetap hormati batas topik
            if len(hasil) == k:
                break
            if i not in hasil and sum(self.topik[h] == self.topik[i] for h in hasil) < self.maks:
                hasil.append(i)
        for i in urut:
            if len(hasil) == k:
                break
            if i not in hasil:
                hasil.append(i)
        return sorted(hasil, key=urut.index)

    def rekomendasi(self, histori, k=5):
        histori = [b for b in histori if b in self.idx]
        if not histori:
            return self.populer_beragam(k)               # cold start
        s = self.model.skor(histori, self.peluruhan)
        urut = list(np.argsort(-s, kind='stable'))
        return [self.ids[i] for i in self._pilih_kuota(urut, histori, k)]


if __name__ == '__main__':
    katalog, riwayat = muat_data()
    rec = RekomenderBeragam(katalog, riwayat)
    histori = list(riwayat[riwayat.id_mhs == 'M01'].id_buku)
    for b in rec.rekomendasi(histori):
        print(' ', b, '|', rec.model.judul[b], '|', rec.topik_buku[b])
    print('Cold start :', [(b, rec.topik_buku[b]) for b in rec.rekomendasi([])])