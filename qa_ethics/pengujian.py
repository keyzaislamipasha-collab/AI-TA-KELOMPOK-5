# Pengujian QA dan Etika - Sistem Rekomendasi Buku Perpustakaan (Kelompok 5)
# Jalankan dari folder utama repo:  python qa_ethics/pengujian.py
# Atau jalankan per cell (tombol "Run Cell" di atas tiap penanda "# %%").

# %% [Cell 1] Persiapan: impor, muat data, bangun tiga model
import sys
import re
import math
import os
from pathlib import Path
from collections import Counter

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent.parent if "__file__" in globals() else Path.cwd()
if not (BASE / "model_engineer").exists():
    BASE = BASE.parent
sys.path.insert(0, str(BASE / "model_engineer"))
sys.path.insert(0, str(BASE / "data_engineer"))

HASIL = BASE / "qa_ethics" / "hasil"
HASIL.mkdir(parents=True, exist_ok=True)

from rekomendasi_populer import muat_data, hitung_popularitas, rekomendasi_populer, FILE_KATALOG, FILE_RIWAYAT
from rekomendasi_tfidf import ModelTFIDF
from keberagaman import RekomenderBeragam

K = 5
katalog, riwayat = muat_data()

# Pembagian data sama persis dengan evaluasi.py: buku terakhir tiap mahasiswa disembunyikan
uji = riwayat.groupby("id_mhs").tail(1)
latih = riwayat.drop(uji.index)

pop = hitung_popularitas(latih)
tfidf = ModelTFIDF(katalog)
beragam = RekomenderBeragam(katalog, latih, maks_per_topik=3)

MODEL = {
    "Populer": lambda h, k=K: rekomendasi_populer(h, pop, k),
    "TF-IDF": lambda h, k=K: tfidf.rekomendasi(h, k) or rekomendasi_populer(h, pop, k),
    "TF-IDF + re-ranking": lambda h, k=K: beragam.rekomendasi(h, k),
}

topik = dict(zip(katalog.id_buku, katalog.topik))
ID_KATALOG = set(katalog.id_buku)
SEMUA_TOPIK = sorted(katalog.topik.unique())

DATA_MHS = []
for mhs, g in riwayat.groupby("id_mhs"):
    g = g.sort_values("urutan")
    DATA_MHS.append({
        "mhs": mhs,
        "histori": list(g.id_buku[:-1]),
        "target": g.id_buku.iloc[-1],
        "favorit": g.topik_favorit.iloc[0].split("|"),
    })

print(f"Katalog: {len(katalog)} buku, {len(SEMUA_TOPIK)} topik")
print(f"Riwayat: {len(riwayat)} baris, {len(DATA_MHS)} mahasiswa")
print(f"Data latih: {len(latih)} baris | data uji: {len(uji)} baris")

# %% [Cell 2] Uji integritas keluaran (3 model x 40 mahasiswa)
PERIKSA = [
    "jumlah rekomendasi = 5",
    "tanpa duplikat",
    "tidak memuat buku yang sudah dipinjam",
    "semua ID ada di katalog",
    "deterministik (dua kali jalan sama)",
]

baris = []
for nama, fn in MODEL.items():
    gagal = Counter()
    for d in DATA_MHS:
        rek = fn(d["histori"])
        if len(rek) != K:
            gagal[PERIKSA[0]] += 1
        if len(rek) != len(set(rek)):
            gagal[PERIKSA[1]] += 1
        if set(rek) & set(d["histori"]):
            gagal[PERIKSA[2]] += 1
        if not set(rek) <= ID_KATALOG:
            gagal[PERIKSA[3]] += 1
        if rek != fn(d["histori"]):
            gagal[PERIKSA[4]] += 1
    for cek in PERIKSA:
        baris.append({
            "Model": nama,
            "Pemeriksaan": cek,
            "Pelanggaran (dari 40)": gagal[cek],
            "Status": "LULUS" if gagal[cek] == 0 else "GAGAL",
        })

df_integritas = pd.DataFrame(baris)
df_integritas.to_csv(HASIL / "uji_integritas.csv", index=False)
print(df_integritas.to_string(index=False))
print(f"\nLulus: {(df_integritas.Status == 'LULUS').sum()} dari {len(df_integritas)} pemeriksaan")

# %% [Cell 3] Uji kasus tepi (input tidak biasa)
b_pertama = katalog.id_buku.iloc[0]
semua_basis_data = list(katalog.id_buku[katalog.topik == "basis data"])
histori_contoh = DATA_MHS[0]["histori"]

KASUS = [
    ("E01 riwayat kosong (mahasiswa baru)", [], K),
    ("E02 ID buku tidak dikenal", ["B999", "XYZ"], K),
    ("E03 campuran ID valid dan tidak valid", [b_pertama, "B999"], K),
    ("E04 riwayat hanya satu buku", [b_pertama], K),
    ("E05 riwayat berisi buku yang sama berulang", [b_pertama] * 3, K),
    ("E06 seluruh buku satu topik sudah dipinjam", semua_basis_data, K),
    ("E07 seluruh katalog sudah dipinjam", list(katalog.id_buku), K),
    ("E08 jumlah diminta (k=200) melebihi sisa katalog", histori_contoh, 200),
]

baris = []
for nama_kasus, histori, k in KASUS:
    for nama, fn in MODEL.items():
        try:
            rek = fn(histori, k)
            masalah = []
            if set(rek) & set(histori):
                masalah.append("buku yang sudah dipinjam ikut direkomendasikan")
            if len(rek) != len(set(rek)):
                masalah.append("ada duplikat")
            if not set(rek) <= ID_KATALOG:
                masalah.append("ID tidak valid")
            status = "LULUS" if not masalah else "GAGAL"
            catatan = f"{len(rek)} item" + ("" if not masalah else " | " + "; ".join(masalah))
        except Exception as e:
            status, catatan = "GAGAL", f"error {type(e).__name__}: {str(e)[:50]}"
        baris.append({"Kasus": nama_kasus, "Model": nama, "Status": status, "Catatan": catatan})

df_tepi = pd.DataFrame(baris)
df_tepi.to_csv(HASIL / "uji_kasus_tepi.csv", index=False)
pd.set_option("display.width", 200, "display.max_colwidth", 80)
print(df_tepi.to_string(index=False))
print(f"\nLulus: {(df_tepi.Status == 'LULUS').sum()} dari {len(df_tepi)} pengujian")

# %% [Cell 4] Bias popularitas dan pemerataan eksposur buku
def gini(x):
    x = np.sort(np.array(x, dtype=float))
    if x.sum() == 0:
        return 0.0
    n = len(x)
    idx = np.arange(1, n + 1)
    return (2 * (idx * x).sum()) / (n * x.sum()) - (n + 1) / n


jumlah_pinjam = pop.reindex(katalog.id_buku).fillna(0)
lima_terpopuler = set(pop.index[:5])

eksposur = {}
baris = []
for nama, fn in MODEL.items():
    semua = [b for d in DATA_MHS for b in fn(d["histori"])]
    frek = Counter(semua)
    eksposur[nama] = np.array([frek.get(b, 0) for b in katalog.id_buku])
    baris.append({
        "Model": nama,
        "Buku unik direkomendasikan": len(frek),
        "Coverage katalog (%)": round(100 * len(frek) / len(katalog), 1),
        "Gini eksposur": round(gini(eksposur[nama]), 3),
        "Slot diisi 5 buku terpopuler (%)": round(100 * sum(1 for b in semua if b in lima_terpopuler) / len(semua), 1),
        "Rata-rata pinjam buku yang direkomendasikan": round(float(np.mean([jumlah_pinjam[b] for b in semua])), 2),
    })

df_bias = pd.DataFrame(baris)
df_bias.to_csv(HASIL / "bias_popularitas.csv", index=False)
print(df_bias.to_string(index=False))
print(f"\nRata-rata pinjam seluruh katalog: {jumlah_pinjam.mean():.2f}")

plt.figure(figsize=(7, 5))
for nama, e in eksposur.items():
    s = np.sort(e)
    kum = np.cumsum(s) / s.sum()
    plt.plot(np.linspace(0, 1, len(s)), kum, label=f"{nama} (Gini {gini(e):.2f})")
plt.plot([0, 1], [0, 1], "--", color="gray", label="Pemerataan sempurna")
plt.xlabel("Proporsi buku (diurutkan dari yang paling jarang muncul)")
plt.ylabel("Proporsi kumulatif eksposur")
plt.title("Kurva Lorenz eksposur buku")
plt.legend()
plt.tight_layout()
plt.savefig(HASIL / "kurva_lorenz.png", dpi=150)
plt.show()

# %% [Cell 5] Keadilan antar topik dan antar kelompok minat mahasiswa
# (a) porsi tiap topik pada seluruh slot rekomendasi, dibandingkan porsi di katalog
porsi_katalog = katalog.topik.value_counts(normalize=True).reindex(SEMUA_TOPIK) * 100
porsi = {"Katalog": porsi_katalog}
for nama, fn in MODEL.items():
    semua = [topik[b] for d in DATA_MHS for b in fn(d["histori"])]
    c = Counter(semua)
    porsi[nama] = pd.Series({t: 100 * c.get(t, 0) / len(semua) for t in SEMUA_TOPIK})
df_porsi = pd.DataFrame(porsi).round(1)
df_porsi.to_csv(HASIL / "porsi_topik.csv")
print("Porsi topik (%) pada seluruh slot rekomendasi:")
print(df_porsi.to_string())

df_porsi.plot(kind="bar", figsize=(10, 5), width=0.8)
plt.ylabel("Porsi (%)")
plt.title("Porsi topik: katalog vs hasil rekomendasi")
plt.xticks(rotation=35, ha="right")
plt.tight_layout()
plt.savefig(HASIL / "porsi_topik.png", dpi=150)
plt.show()

# (b) rata-rata Precision@5 menurut kelompok minat (topik favorit mahasiswa)
baris = []
for nama, fn in MODEL.items():
    prec_topik = {t: [] for t in SEMUA_TOPIK}
    for d in DATA_MHS:
        rek = fn(d["histori"])
        p = np.mean([topik[b] in d["favorit"] for b in rek])
        for t in d["favorit"]:
            prec_topik[t].append(p)
    rata = {t: np.mean(v) for t, v in prec_topik.items() if v}
    baris.append({
        "Model": nama,
        "Kelompok terbaik": f"{max(rata, key=rata.get)} ({max(rata.values()):.2f})",
        "Kelompok terendah": f"{min(rata, key=rata.get)} ({min(rata.values()):.2f})",
        "Selisih": round(max(rata.values()) - min(rata.values()), 3),
    })
df_kelompok = pd.DataFrame(baris)
df_kelompok.to_csv(HASIL / "keadilan_kelompok.csv", index=False)
print("\nPrecision@5 menurut kelompok minat:")
print(df_kelompok.to_string(index=False))

# %% [Cell 6] Pemeriksaan privasi dan penanganan data pribadi
POLA_PII = {
    "email": r"[\w\.-]+@[\w\.-]+\.\w+",
    "telepon": r"(?:\+62|62|0)8[1-9][0-9]{6,10}",
    "NIK 16 digit": r"\b\d{16}\b",
}

hasil_privasi = []


def catat(kode, pemeriksaan, status, keterangan):
    hasil_privasi.append({"Kode": kode, "Pemeriksaan": pemeriksaan, "Status": status, "Keterangan": keterangan})


# P1-P3: perilaku fungsi pseudonim
try:
    from pseudonimisasi import pseudonim
    catat("P01", "Pseudonim konsisten untuk ID yang sama",
          "LULUS" if pseudonim("M01") == pseudonim("M01") else "GAGAL", "M01 diproses dua kali")
    catat("P02", "ID berbeda menghasilkan kode berbeda",
          "LULUS" if pseudonim("M01") != pseudonim("M02") else "GAGAL", "M01 vs M02")
    catat("P03", "Kode samaran tidak memuat ID asli",
          "LULUS" if "M01" not in pseudonim("M01") else "GAGAL", pseudonim("M01"))
except Exception as e:
    catat("P01-03", "Fungsi pseudonim", "GAGAL", f"tidak bisa diimpor: {e}")

# P4: apakah data yang dibaca model sudah berisi ID samaran
id_model = riwayat.id_mhs.astype(str)
sudah_samaran = id_model.str.startswith("MHS_").all()
catat("P04", "Model membaca data dengan ID mahasiswa samaran",
      "LULUS" if sudah_samaran else "PERHATIAN",
      f"{Path(FILE_RIWAYAT).name} berisi ID seperti '{id_model.iloc[0]}'"
      + ("" if sudah_samaran else "; pseudonimisasi hanya diterapkan ke riwayat_bersih.csv"))

# P5: berkas hasil pseudonimisasi
f_bersih = BASE / "data" / "riwayat_bersih.csv"
if f_bersih.exists():
    rb = pd.read_csv(f_bersih)
    ok = rb.id_mhs.astype(str).str.fullmatch(r"MHS_[0-9A-F]{10}").all()
    catat("P05", "riwayat_bersih.csv hanya berisi ID samaran",
          "LULUS" if ok else "GAGAL", f"{len(rb)} baris diperiksa")
else:
    catat("P05", "riwayat_bersih.csv hanya berisi ID samaran", "PERHATIAN",
          "berkas belum ada, jalankan data_engineer/pengolahan_data.py")

# P6: kunci (salt) pseudonimisasi
sumber = (BASE / "data_engineer" / "pseudonimisasi.py").read_text(encoding="utf-8")
salt_bawaan = "salt-kelompok-5" in sumber and not os.environ.get("PSEUDO_SALT")
catat("P06", "Kunci pseudonimisasi tidak tertulis di kode",
      "PERHATIAN" if salt_bawaan else "LULUS",
      "memakai nilai bawaan yang terlihat di repositori" if salt_bawaan else "memakai environment variable")

# P7: kolom turunan yang menggambarkan minat
catat("P07", "Tidak ada kolom profil minat di data model",
      "PERHATIAN" if "topik_favorit" in riwayat.columns else "LULUS",
      "kolom topik_favorit ada; pada data nyata ini adalah atribut minat turunan" if "topik_favorit" in riwayat.columns else "tidak ada")

# P8: pola data pribadi pada seluruh kolom teks
temuan = 0
for nama_df, df_ in (("katalog", katalog), ("riwayat", riwayat)):
    for kol in df_.columns:
        if pd.api.types.is_numeric_dtype(df_[kol]):
            continue
        teks = df_[kol].astype(str)
        for pola in POLA_PII.values():
            temuan += int(teks.str.contains(pola, regex=True).sum())
catat("P08", "Tidak ada email, telepon, atau NIK di data",
      "LULUS" if temuan == 0 else "GAGAL", f"{temuan} temuan")

df_privasi = pd.DataFrame(hasil_privasi)
df_privasi.to_csv(HASIL / "uji_privasi.csv", index=False)
pd.set_option("display.width", 220, "display.max_colwidth", 95)
print(df_privasi.to_string(index=False))

# %% [Cell 7] Ketidakpastian evaluasi dan pembanding acak
def wilson(x, n, z=1.96):
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


hit_per_model = {}
for nama, fn in MODEL.items():
    hit_per_model[nama] = np.array([d["target"] in fn(d["histori"]) for d in DATA_MHS])

# pembanding: rekomendasi acak (dari buku yang belum dipinjam), diulang 300 kali
rng = np.random.default_rng(5)
semua_id = list(katalog.id_buku)
hit_acak, prec_acak = [], []
for _ in range(300):
    h, p = [], []
    for d in DATA_MHS:
        sisa = [b for b in semua_id if b not in set(d["histori"])]
        rek = list(rng.choice(sisa, K, replace=False))
        h.append(d["target"] in rek)
        p.append(np.mean([topik[b] in d["favorit"] for b in rek]))
    hit_acak.append(np.mean(h))
    prec_acak.append(np.mean(p))

baris = []
for nama, h in hit_per_model.items():
    lo, hi = wilson(int(h.sum()), len(h))
    baris.append({"Model": nama, "Hit": f"{int(h.sum())}/{len(h)}", "HitRate@5": round(h.mean(), 3),
                  "Interval 95%": f"{lo:.2f} - {hi:.2f}"})
baris.append({"Model": "Acak (rata-rata 300 ulangan)", "Hit": "-", "HitRate@5": round(float(np.mean(hit_acak)), 3),
              "Interval 95%": f"{np.percentile(hit_acak, 2.5):.2f} - {np.percentile(hit_acak, 97.5):.2f}"})
df_ketidakpastian = pd.DataFrame(baris)
df_ketidakpastian.to_csv(HASIL / "ketidakpastian_evaluasi.csv", index=False)
print(df_ketidakpastian.to_string(index=False))
print(f"\nPrecision@5 pembanding acak: {np.mean(prec_acak):.3f} (Populer di evaluasi.py: 0.275)")

a, b = hit_per_model["TF-IDF"], hit_per_model["TF-IDF + re-ranking"]
print(f"TF-IDF vs re-ranking: hanya TF-IDF benar = {int((a & ~b).sum())}, hanya re-ranking benar = {int((~a & b).sum())}")

fig, ax = plt.subplots(figsize=(7, 4))
nama_m = list(hit_per_model)
nilai = [hit_per_model[n].mean() for n in nama_m]
batas = [wilson(int(hit_per_model[n].sum()), len(DATA_MHS)) for n in nama_m]
ax.bar(nama_m, nilai, color=["#b0b0b0", "#7b4fbf", "#e07aa8"],
       yerr=[[v - l for v, (l, h) in zip(nilai, batas)], [h - v for v, (l, h) in zip(nilai, batas)]], capsize=6)
ax.axhline(np.mean(hit_acak), color="red", linestyle="--", label="Acak")
ax.set_ylabel("HitRate@5")
ax.set_title("HitRate@5 dengan interval kepercayaan 95% (n = 40)")
ax.legend()
plt.tight_layout()
plt.savefig(HASIL / "hitrate_interval.png", dpi=150)
plt.show()

# %% [Cell 8] Ringkasan seluruh pengujian
def hitung(df, kolom="Status"):
    return {s: int((df[kolom] == s).sum()) for s in ("LULUS", "GAGAL", "PERHATIAN") if (df[kolom] == s).any()}


ringkasan = pd.DataFrame([
    {"Kelompok uji": "Integritas keluaran (Cell 2)", "Jumlah": len(df_integritas), "Hasil": str(hitung(df_integritas))},
    {"Kelompok uji": "Kasus tepi (Cell 3)", "Jumlah": len(df_tepi), "Hasil": str(hitung(df_tepi))},
    {"Kelompok uji": "Privasi (Cell 6)", "Jumlah": len(df_privasi), "Hasil": str(hitung(df_privasi))},
])
ringkasan.to_csv(HASIL / "ringkasan.csv", index=False)
print(ringkasan.to_string(index=False))

print("\nPemeriksaan yang GAGAL atau perlu PERHATIAN:")
for df_, kolom in ((df_integritas, ["Model", "Pemeriksaan"]), (df_tepi, ["Kasus", "Model"]), (df_privasi, ["Kode", "Pemeriksaan"])):
    sisa = df_[df_.Status != "LULUS"]
    for _, r in sisa.iterrows():
        print(f"  [{r.Status}] " + " | ".join(str(r[c]) for c in kolom))
print(f"\nSemua keluaran tersimpan di: {HASIL}")