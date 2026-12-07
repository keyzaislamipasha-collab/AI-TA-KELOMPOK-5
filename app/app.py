from pathlib import Path
import sys

from flask import Flask, render_template, jsonify

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.database import buat_database, simpan_log, ambil_log

from model_engineer.rekomendasi_populer import (
    muat_data,
    hitung_popularitas,
    rekomendasi_populer
)

from model_engineer.rekomendasi_tfidf import ModelTFIDF


app = Flask(__name__)

# Memuat data katalog dan riwayat peminjaman
katalog, riwayat = muat_data()

# Menyamakan tipe ID menjadi string
katalog["id_buku"] = katalog["id_buku"].astype(str)
riwayat["id_buku"] = riwayat["id_buku"].astype(str)
riwayat["id_mhs"] = riwayat["id_mhs"].astype(str)

# Membuat model rekomendasi
model = ModelTFIDF(katalog)
popularitas = hitung_popularitas(riwayat)

daftar_mahasiswa = set(riwayat["id_mhs"].unique())
daftar_buku = set(katalog["id_buku"].unique())

# Menyiapkan database
buat_database()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/rekomendasi/<id_mhs>")
def rekomendasi(id_mhs):
    id_mhs = id_mhs.strip().upper()

    if id_mhs not in daftar_mahasiswa:
        return jsonify({
            "status": "error",
            "pesan": "ID mahasiswa tidak ditemukan."
        }), 404

    histori = list(
        riwayat[riwayat["id_mhs"] == id_mhs]
        .sort_values("urutan")["id_buku"]
    )

    if histori:
        hasil = model.rekomendasi(histori, k=5)
        jenis = "tfidf"
    else:
        hasil = rekomendasi_populer(histori, popularitas, k=5)
        jenis = "buku_terpopuler"

    data_hasil = []

    for id_buku in hasil:
        buku = katalog[katalog["id_buku"] == id_buku].iloc[0]

        if jenis == "tfidf":
            alasan = model.alasan(histori, id_buku)
        else:
            alasan = "Direkomendasikan berdasarkan popularitas buku."

        data_hasil.append({
            "id_buku": id_buku,
            "judul": buku["judul"],
            "topik": buku["topik"],
            "deskripsi": buku["deskripsi"],
            "alasan": alasan
        })

    simpan_log(id_mhs, jenis)

    return jsonify({
        "status": "success",
        "id_mahasiswa": id_mhs,
        "jenis_rekomendasi": jenis,
        "jumlah": len(data_hasil),
        "rekomendasi": data_hasil
    })


@app.route("/buku/<id_buku>/mirip")
def buku_mirip(id_buku):
    id_buku = id_buku.strip().upper()

    if id_buku not in daftar_buku:
        return jsonify({
            "status": "error",
            "pesan": "ID buku tidak ditemukan."
        }), 404

    hasil = model.mirip(id_buku, k=5)
    data_hasil = []

    for id_rekomendasi in hasil:
        buku = katalog[
            katalog["id_buku"] == id_rekomendasi
        ].iloc[0]

        data_hasil.append({
            "id_buku": id_rekomendasi,
            "judul": buku["judul"],
            "topik": buku["topik"],
            "deskripsi": buku["deskripsi"]
        })

    simpan_log(None, "buku_mirip")

    return jsonify({
        "status": "success",
        "id_buku": id_buku,
        "jumlah": len(data_hasil),
        "buku_mirip": data_hasil
    })


@app.route("/buku/<id_buku>")
def detail_buku(id_buku):
    id_buku = id_buku.strip().upper()

    data = katalog[katalog["id_buku"] == id_buku]

    if data.empty:
        return jsonify({
            "status": "error",
            "pesan": "ID buku tidak ditemukan."
        }), 404

    buku = data.iloc[0]

    simpan_log(None, "detail_buku")

    return jsonify({
        "status": "success",
        "buku": {
            "id_buku": buku["id_buku"],
            "judul": buku["judul"],
            "topik": buku["topik"],
            "deskripsi": buku["deskripsi"]
        }
    })


@app.route("/riwayat")
def riwayat_aktivitas():
    data = ambil_log()

    hasil = []

    for item in data:
        hasil.append({
            "id": item[0],
            "id_mahasiswa": item[1],
            "jenis_rekomendasi": item[2],
            "waktu": item[3]
        })

    return jsonify({
        "status": "success",
        "riwayat": hasil
    })


if __name__ == "__main__":
    app.run(debug=True)