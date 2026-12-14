"""Kartu 3: evaluasi leave-one-out (HitRate@5, Precision@5, keberagaman, coverage).
Jalankan dari folder utama repo:  python model_engineer/evaluasi.py"""
import numpy as np
import pandas as pd
try:
    from .rekomendasi_populer import muat_data, hitung_popularitas, rekomendasi_populer, ROOT
    from .rekomendasi_tfidf import ModelTFIDF
    from .keberagaman import RekomenderBeragam
except ImportError:
    from rekomendasi_populer import muat_data, hitung_popularitas, rekomendasi_populer, ROOT
    from rekomendasi_tfidf import ModelTFIDF
    from keberagaman import RekomenderBeragam

K = 5


def evaluasi(katalog, riwayat, fungsi_rek, k=K):
    """fungsi_rek(histori) -> list id_buku. Buku terakhir tiap mahasiswa disembunyikan."""
    topik = dict(zip(katalog.id_buku, katalog.topik))
    hit, prec, beda, semua = [], [], [], set()
    for mhs, g in riwayat.groupby('id_mhs'):
        g = g.sort_values('urutan')
        histori, target = list(g.id_buku[:-1]), g.id_buku.iloc[-1]
        favorit = g.topik_favorit.iloc[0].split('|')       # hanya untuk evaluasi
        rek = fungsi_rek(histori)[:k]
        tp = [topik[b] for b in rek]
        hit.append(target in rek)
        prec.append(sum(t in favorit for t in tp) / k)
        beda.append(len(set(tp)))
        semua.update(rek)
    return {'HitRate@5': np.mean(hit), 'Precision@5': np.mean(prec),
            'Topik berbeda/5': np.mean(beda), 'Coverage': len(semua) / len(katalog)}



if __name__ == '__main__':
    katalog, riwayat = muat_data()
    uji = riwayat.groupby('id_mhs').tail(1)
    latih = riwayat.drop(uji.index)
    pop = hitung_popularitas(latih)

    # Model TF-IDF standar
    tfidf = ModelTFIDF(katalog)

    # Model TF-IDF Bigram
    tfidf_bigram = ModelTFIDF(katalog, ngram=(1, 2))

    # Model keberagaman
    beragam = RekomenderBeragam(katalog, latih, maks_per_topik=3)

    hasil = {
        'Populer': evaluasi(
            katalog, riwayat,
            lambda h: rekomendasi_populer(h, pop)
        ),

        'TF-IDF': evaluasi(
            katalog, riwayat,
            lambda h: tfidf.rekomendasi(h) or rekomendasi_populer(h, pop)
        ),

        'TF-IDF Bigram': evaluasi(
            katalog, riwayat,
            lambda h: tfidf_bigram.rekomendasi(h) or rekomendasi_populer(h, pop)
        ),

        'TF-IDF + re-ranking': evaluasi(
            katalog, riwayat,
            beragam.rekomendasi
        ),
    }

    df = pd.DataFrame(hasil).T
    df['Coverage'] = (df['Coverage'] * 100).round(1).astype(str) + '%'
    teks = df.round(3).to_markdown()
    print(teks)

    (ROOT / 'docs').mkdir(exist_ok=True)
    (ROOT / 'docs' / 'hasil_model.md').write_text(
        '# Hasil Model (leave-one-out)\n\n' + teks + '\n',
        encoding='utf-8'
    )
    print('\nTersimpan di docs/hasil_model.md')
