import hashlib
import mysql.connector


def get_connection():
    """Buat koneksi baru ke database MySQL koperasi_simpan_pinjam."""
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="koperasi_simpan_pinjam",
        use_pure=True,
    )


def koneksi():
    """Alias koneksi() agar tetap kompatibel dengan connectiondb.py awal."""
    return get_connection()


def hash_password(password):
    """Hash password menggunakan SHA-256 hex agar sesuai dengan SHA2(..., 256) di SQL."""
    return hashlib.sha256(str(password).encode("utf-8")).hexdigest()


def format_rupiah(nilai):
    """Format angka numerik menjadi string Rupiah, contoh: Rp 1.500.000."""
    try:
        angka = int(round(float(nilai or 0)))
    except (TypeError, ValueError):
        angka = 0
    neg = "-" if angka < 0 else ""
    angka = abs(angka)
    return f"{neg}Rp {angka:,}".replace(",", ".")


def format_tanggal(tgl):
    """Format objek date/datetime atau string YYYY-MM-DD menjadi dd-mm-YYYY."""
    if tgl is None:
        return "-"
    if hasattr(tgl, "strftime"):
        return tgl.strftime("%d-%m-%Y")
    teks = str(tgl).strip()
    if not teks or teks.lower() == "none":
        return "-"
    bagian = teks.split(" ")[0].split("-")
    if len(bagian) == 3 and len(bagian[0]) == 4:
        return f"{bagian[2]}-{bagian[1]}-{bagian[0]}"
    return teks
