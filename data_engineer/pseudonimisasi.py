import hashlib
import hmac
import os

# Kunci rahasia. Idealnya disimpan di environment variable, bukan di GitHub.
SALT = os.environ.get("PSEUDO_SALT", "salt-kelompok-5").encode("utf-8")


def pseudonim(id_asli):
    """Ubah ID mahasiswa menjadi kode samaran, contoh: M01 -> MHS_A3F9C1D2E4"""
    h = hmac.new(SALT, str(id_asli).strip().encode("utf-8"), hashlib.sha256).hexdigest()
    return "MHS_" + h[:10].upper()


if __name__ == "__main__":
    # Tes: dua baris ini harus menghasilkan kode yang SAMA
    print(pseudonim("M01"))
    print(pseudonim("M01"))
    print(pseudonim("M02"))