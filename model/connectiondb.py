import hashlib
import mysql.connector


def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        port=3307,
        password="",
        database="koperasi_simpan_pinjam",
        use_pure=True,
    )

#Alias koneksi() agar tetap kompatibel dengan connectiondb.py awal.
def koneksi():
    return get_connection()

#Hash password menggunakan SHA-256 hex agar sesuai dengan SHA2(..., 256) di SQL.
def hash_password(password):
    return hashlib.sha256(str(password).encode("utf-8")).hexdigest()


#Format angka numerik jadi string rupiah
def format_rupiah(nilai):
    try:
        angka = int(round(float(nilai or 0)))
    except (TypeError, ValueError):
        angka = 0
    neg = "-" if angka < 0 else ""
    angka = abs(angka)
    return f"{neg}Rp {angka:,}".replace(",", ".")

#Format objek date/datetime atau string YYYY-MM-DD menjadi dd-mm-YYYY.
def format_tanggal(tgl):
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

#Isi kolom kode_* jika bukan generated column (kompatibel MySQL & MariaDB).
def set_kode_otomatis(cursor, table, pk_col, kode_col, row_id, prefix, width):
    cursor.execute(
        "SELECT EXTRA FROM information_schema.COLUMNS "
        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND COLUMN_NAME = %s",
        (table, kode_col),
    )
    info = cursor.fetchone()
    if info:
        extra = info.get("EXTRA", "") if isinstance(info, dict) else info[0]
        if "GENERATED" in str(extra).upper():
            return
    kode = f"{prefix}-{int(row_id):0{width}d}"
    cursor.execute(
        f"UPDATE `{table}` SET `{kode_col}` = %s WHERE `{pk_col}` = %s",
        (kode, int(row_id)),
    )
