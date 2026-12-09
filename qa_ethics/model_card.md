# Model Card: Sistem Rekomendasi Buku Perpustakaan

Kelompok 5, mata kuliah Kecerdasan Buatan, Program Studi Informatika, Universitas Negeri Padang.

## 1. Ringkasan

Sistem ini merekomendasikan 5 buku kepada mahasiswa berdasarkan riwayat peminjamannya. Ada tiga pendekatan yang dibandingkan:

1. **Populer:** buku yang paling sering dipinjam dan belum pernah dipinjam mahasiswa tersebut (baseline).
2. **TF-IDF:** buku yang paling mirip isinya dengan buku-buku yang pernah dipinjam, dihitung dari judul dan deskripsi memakai TF-IDF dan cosine similarity.
3. **TF-IDF + re-ranking keberagaman:** hasil TF-IDF diatur ulang dengan kuota topik (metode D'Hondt, maksimal 3 buku per topik) agar tidak seragam. Mahasiswa tanpa riwayat dilayani dengan buku populer yang dipilih satu per topik.

## 2. Tujuan penggunaan

- Demonstrasi dan pembelajaran tentang sistem rekomendasi berbasis konten.
- Usulan fitur "buku untuk Anda" di perpustakaan kampus, sebagai prototipe.

## 3. Di luar cakupan

- Belum layak dipakai di layanan perpustakaan sungguhan. Seluruh pengujian memakai data sintetis.
- Tidak boleh dipakai untuk menilai atau menyaring mahasiswa.
- Tidak mempertimbangkan faktor lain seperti mata kuliah, semester, atau ketersediaan buku.

## 4. Data

| Item | Keterangan |
|------|------------|
| Katalog | 120 buku, 8 topik (masing-masing 15 buku), kolom: id_buku, topik, judul, deskripsi |
| Riwayat | 292 peminjaman dari 40 mahasiswa, kolom: id_mhs, urutan, id_buku, topik_favorit |
| Sumber | Data sintetis dari `buat_dataset.py` dengan seed 5 |
| Cara dibuat | Setiap mahasiswa diberi 2 topik favorit; 80% peminjamannya dari topik favorit dan 20% dari topik acak |
| Pembersihan | `pengolahan_data.py` menghapus baris kosong, duplikat, dan peminjaman buku yang tidak ada di katalog, lalu memberi ID samaran pada mahasiswa |

Karena data dibuat dengan aturan di atas, pola minat mahasiswa sudah "bersih" dan lebih mudah ditebak daripada perilaku peminjam sungguhan.

## 5. Evaluasi

Metode: leave-one-out. Buku terakhir tiap mahasiswa disembunyikan, lalu dicek apakah muncul di 5 rekomendasi (HitRate@5).

| Model | HitRate@5 | Precision@5 | Topik berbeda per 5 buku | Coverage |
|-------|-----------|-------------|--------------------------|----------|
| Populer | 0,025 | 0,275 | 2,225 | 6,7% |
| TF-IDF | 0,175 | 0,960 | 1,175 | 67,5% |
| TF-IDF + re-ranking | 0,250 | 0,880 | 2,475 | 69,2% |

Hasil pengujian QA (`qa_ethics/pengujian.py`):

| Pemeriksaan | Hasil |
|-------------|-------|
| Integritas keluaran (jumlah, duplikat, buku sudah dipinjam, ID valid, determinisme) | 15 dari 15 lulus |
| Kasus tepi | 19 dari 24 lulus |
| Gini eksposur buku | Populer 0,950; TF-IDF 0,565; re-ranking 0,550 |
| Selisih Precision@5 antar kelompok minat | Populer 0,483; TF-IDF 0,143; re-ranking 0,173 |
| Pemeriksaan privasi | 4 lulus, 4 perlu perhatian |

## 6. Keterbatasan dan bias

- **Sampel kecil.** Evaluasi hanya memakai 40 mahasiswa. HitRate TF-IDF (0,175) punya interval kepercayaan 95% sekitar 0,09 sampai 0,32, sedangkan re-ranking (0,250) sekitar 0,14 sampai 0,40. Kedua interval saling tumpang tindih, jadi keunggulan re-ranking atas TF-IDF belum bisa dipastikan.
- **Precision dihitung dari label simulasi.** Precision@5 memakai `topik_favorit`, yaitu aturan yang dipakai saat data dibuat. Nilainya tinggi karena model menangkap pola buatan itu, dan tidak otomatis berarti sama baiknya pada mahasiswa sungguhan. Sebagai pembanding, rekomendasi acak menghasilkan Precision@5 sekitar 0,22.
- **Bias popularitas pada baseline.** Model Populer hanya mengulang 8 buku yang sama, 85,5% slotnya terisi 5 buku terpopuler, dan 5 dari 8 topik tidak pernah muncul (0%). Topik kecerdasan buatan mengambil 59,5% slot dan pemrograman web 35,5%.
- **Trade-off keberagaman.** Re-ranking menaikkan jumlah topik berbeda dari 1,175 menjadi 2,475 dengan harga Precision@5 turun dari 0,960 menjadi 0,880.
- **Terbatas pada teks.** TF-IDF hanya mencocokkan kata di judul dan deskripsi, tidak memahami makna. Deskripsi buku di data ini dibuat dari kumpulan kata kunci per topik.
- **Batas kandidat.** TF-IDF dan re-ranking bisa memunculkan buku yang sudah dipinjam jika jumlah kandidat yang tersisa lebih sedikit dari jumlah yang diminta (kasus E06 sampai E08). Pada penggunaan normal (5 buku, riwayat 7 buku) hal ini tidak terjadi.

## 7. Pertimbangan etika

**Privasi.** Riwayat peminjaman menggambarkan minat dan kebiasaan membaca seseorang, sehingga ID mahasiswa diganti kode samaran memakai HMAC-SHA256 (`pseudonimisasi.py`). Pemeriksaan otomatis tidak menemukan email, nomor telepon, atau NIK di data. Ada tiga catatan yang perlu dibenahi sebelum dipakai pada data nyata:

- Model saat ini membaca `riwayat_pinjam.csv` yang masih berisi ID asli, bukan `riwayat_bersih.csv` yang sudah berisi ID samaran.
- Kunci pseudonimisasi bawaan (`salt-kelompok-5`) tertulis di kode dan ikut terunggah ke GitHub. Pada data nyata kunci harus disimpan di environment variable `PSEUDO_SALT`.
- Kolom `topik_favorit` adalah profil minat turunan. Pada data nyata kolom ini tidak boleh disimpan atau dipakai selain untuk evaluasi.

**Keadilan.** Rekomendasi tidak boleh hanya menguntungkan topik atau buku yang sudah populer. Karena itu eksposur diukur dengan coverage dan koefisien Gini, dan porsi tiap topik dibandingkan dengan porsi di katalog (12,5% per topik).

**Transparansi.** Setiap rekomendasi TF-IDF disertai alasan, misalnya `Karena Anda meminjam "<judul>"` (fungsi `alasan()`), sehingga mahasiswa tahu mengapa buku itu muncul.

**Kontrol pengguna.** Pada versi nyata, mahasiswa sebaiknya bisa menonaktifkan personalisasi. Mode cold start di `keberagaman.py` sudah menyediakan jalurnya.

## 8. Mitigasi dan saran perbaikan

1. Menyaring buku yang sudah dipinjam secara eksplisit (misalnya hanya mengambil kandidat dengan skor di atas -1) agar kasus E06 sampai E08 lulus.
2. Mengalihkan `muat_data()` ke `riwayat_bersih.csv`, dan memindahkan kunci pseudonimisasi ke environment variable.
3. Menambah jumlah mahasiswa pada evaluasi, atau mengulang evaluasi dengan beberapa seed, supaya perbandingan TF-IDF dan re-ranking lebih meyakinkan.
4. Menguji dengan data peminjaman sungguhan (dengan izin dan anonimisasi) sebelum dipakai di layanan nyata.
5. Menambah ukuran keberagaman lain, misalnya keberagaman judul dalam satu topik.

## 9. Pemeliharaan

- Hasil pengujian dibuat ulang dengan `python qa_ethics/pengujian.py` setiap kali model atau data berubah.
- Seluruh keluaran pengujian tersimpan di `qa_ethics/hasil/`.