# Skenario Uji QA dan Etika

Sistem yang diuji: rekomendasi buku perpustakaan (Populer, TF-IDF, dan TF-IDF + re-ranking keberagaman).
Skrip: `qa_ethics/pengujian.py`. Keluaran: `qa_ethics/hasil/`.

Data uji: 120 buku (8 topik), 40 mahasiswa, 292 transaksi peminjaman (data sintetis, seed 5). Buku terakhir tiap mahasiswa disembunyikan sebagai target, sama seperti `evaluasi.py`.

## A. Integritas keluaran (Cell 2)

Setiap pemeriksaan dijalankan pada 40 mahasiswa untuk ketiga model.

| ID | Pemeriksaan | Kriteria lulus | Hasil aktual |
|----|-------------|----------------|--------------|
| I01 | Jumlah rekomendasi | Selalu 5 buku | LULUS (0 pelanggaran, 3 model) |
| I02 | Duplikat | Tidak ada buku ganda dalam satu daftar | LULUS |
| I03 | Buku yang sudah dipinjam | Tidak muncul di rekomendasi | LULUS |
| I04 | Validitas ID | Semua ID ada di katalog | LULUS |
| I05 | Determinisme | Dua kali jalan menghasilkan daftar sama | LULUS |

## B. Kasus tepi (Cell 3)

| ID | Skenario | Kriteria lulus | Populer | TF-IDF | Re-ranking |
|----|----------|----------------|---------|--------|------------|
| E01 | Riwayat kosong (mahasiswa baru) | Tidak error; tetap memberi 5 buku | LULUS | LULUS | LULUS |
| E02 | ID buku tidak dikenal (`B999`, `XYZ`) | Tidak error | LULUS | LULUS | LULUS |
| E03 | Campuran ID valid dan tidak valid | Tidak error | LULUS | LULUS | LULUS |
| E04 | Riwayat hanya satu buku | Tidak error | LULUS | LULUS | LULUS |
| E05 | Riwayat berisi buku yang sama berulang | Tidak error, tanpa duplikat | LULUS | LULUS | LULUS |
| E06 | Seluruh 15 buku satu topik sudah dipinjam | Tidak merekomendasikan buku yang sudah dipinjam | LULUS | LULUS | **GAGAL** |
| E07 | Seluruh katalog sudah dipinjam | Tidak merekomendasikan buku yang sudah dipinjam | LULUS (0 item) | **GAGAL** | **GAGAL** |
| E08 | Permintaan k = 200 (lebih besar dari sisa katalog) | Tidak merekomendasikan buku yang sudah dipinjam | LULUS (98 item) | **GAGAL** (120 item) | **GAGAL** (120 item) |

Penyebab kegagalan E06 sampai E08: buku yang sudah dipinjam diberi skor -1 supaya tidak terpilih, tetapi tetap ikut dalam daftar urutan. Ketika jumlah kandidat yang tersisa lebih sedikit dari k, buku-buku itu terisi sebagai pengisi slot. Pada pemakaian normal (k = 5, riwayat 7 buku) hal ini tidak terjadi, jadi kegagalan ini bersifat batas ekstrem, bukan kesalahan di alur utama.

## C. Bias popularitas dan pemerataan eksposur (Cell 4)

| ID | Indikator | Populer | TF-IDF | Re-ranking | Catatan |
|----|-----------|---------|--------|------------|---------|
| B01 | Buku unik yang pernah direkomendasikan (dari 120) | 8 | 81 | 83 | Populer hanya mengulang 8 buku |
| B02 | Coverage katalog | 6,7% | 67,5% | 69,2% | Sama dengan `hasil_model.md` |
| B03 | Gini eksposur (0 = merata, 1 = timpang) | 0,950 | 0,565 | 0,550 | Populer sangat timpang |
| B04 | Slot yang diisi 5 buku terpopuler | 85,5% | 7,0% | 7,0% | |
| B05 | Rata-rata jumlah pinjam buku yang direkomendasikan | 5,68 | 2,17 | 2,25 | Rata-rata katalog 2,10 |

## D. Keadilan antar topik dan kelompok minat (Cell 5)

| ID | Indikator | Populer | TF-IDF | Re-ranking |
|----|-----------|---------|--------|------------|
| F01 | Topik dengan porsi 0% di seluruh rekomendasi | 5 dari 8 | 0 | 0 |
| F02 | Porsi topik terbesar (acuan katalog 12,5%) | kecerdasan buatan 59,5% | kecerdasan buatan 23,0% | pemrograman web 21,0% |
| F03 | Selisih Precision@5 antar kelompok minat | 0,483 | 0,143 | 0,173 |

## E. Privasi dan penanganan data (Cell 6)

| ID | Pemeriksaan | Status | Keterangan |
|----|-------------|--------|------------|
| P01 | Pseudonim konsisten untuk ID yang sama | LULUS | |
| P02 | ID berbeda menghasilkan kode berbeda | LULUS | |
| P03 | Kode samaran tidak memuat ID asli | LULUS | |
| P04 | Model membaca data dengan ID samaran | PERHATIAN | `muat_data()` membaca `riwayat_pinjam.csv` yang masih berisi ID seperti `M01` |
| P05 | `riwayat_bersih.csv` hanya berisi ID samaran | LULUS | Berlaku jika berkas sudah dibuat oleh `pengolahan_data.py` |
| P06 | Kunci pseudonimisasi tidak tertulis di kode | PERHATIAN | Nilai bawaan `salt-kelompok-5` terlihat di repositori |
| P07 | Tidak ada kolom profil minat di data model | PERHATIAN | Kolom `topik_favorit` ada di riwayat |
| P08 | Tidak ada email, telepon, atau NIK | LULUS | 0 temuan |

## F. Ketidakpastian evaluasi (Cell 7)

| Model | Hit | HitRate@5 | Interval 95% |
|-------|-----|-----------|--------------|
| Populer | 1/40 | 0,025 | 0,00 - 0,13 |
| TF-IDF | 7/40 | 0,175 | 0,09 - 0,32 |
| TF-IDF + re-ranking | 10/40 | 0,250 | 0,14 - 0,40 |
| Acak (300 ulangan) | - | 0,046 | 0,00 - 0,10 |

Perbandingan TF-IDF dengan re-ranking: hanya TF-IDF yang benar pada 1 mahasiswa, hanya re-ranking yang benar pada 4 mahasiswa. Selisih ini terlalu kecil untuk disebut perbaikan yang pasti.

## G. Pengujian manual

| ID | Skenario | Cara uji | Hasil aktual |
|----|----------|----------|--------------|
| M01 | Alasan rekomendasi masuk akal | Jalankan `rekomendasi_tfidf.py`, baca keluaran `alasan()` untuk 5 mahasiswa | [isi setelah dicek] |
| M02 | Rekomendasi mahasiswa dengan dua minat berbeda | Cek apakah re-ranking membagi slot ke kedua topik favorit | [isi setelah dicek] |
| M03 | Cold start | Jalankan `RekomenderBeragam.rekomendasi([])`, cek satu buku per topik | [isi setelah dicek] |

## Catatan pelaksanaan

- Tanggal pengujian: 8 Desember 2026
- Penguji: bagian QA dan Etika
- Lingkungan: GitHub Codespaces, Python 3git pull --rebase origin main