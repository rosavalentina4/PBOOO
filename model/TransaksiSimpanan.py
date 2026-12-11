from datetime import date
from model.connectiondb import get_connection, set_kode_otomatis


#Model untuk tabel transaksi_simpanan dan view v_riwayat_transaksi.
class TransaksiSimpanan:

    #Ambil riwayat transaksi simpanan untuk Admin & Petugas.
    def select_data_tabel(self, tgl_dari=None, tgl_sampai=None, jenis="Semua Jenis", keyword=""):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT t.id_transaksi, t.kode_transaksi, t.tanggal, t.id_anggota, "
                "a.kode_anggota, ua.nama_lengkap AS nama_anggota, "
                "t.jenis, t.kategori, t.nominal, t.saldo_sebelum, t.saldo_sesudah, "
                "up.nama_lengkap AS nama_petugas, t.keterangan "
                "FROM transaksi_simpanan t "
                "JOIN anggota a ON a.id_anggota = t.id_anggota "
                "JOIN users ua ON ua.id_user = a.id_user "
                "JOIN users up ON up.id_user = t.id_petugas "
                "WHERE 1=1"
            )
            params = []

            if tgl_dari:
                sql += " AND t.tanggal >= %s"
                params.append(tgl_dari)
            if tgl_sampai:
                sql += " AND t.tanggal <= %s"
                params.append(tgl_sampai)

            jns = str(jenis or "").strip().lower()
            if jns in ("setoran", "penarikan"):
                sql += " AND t.jenis = %s"
                params.append(jns)

            kw = str(keyword or "").strip()
            if kw:
                sql += (
                    " AND (t.kode_transaksi LIKE %s OR a.kode_anggota LIKE %s "
                    "OR ua.nama_lengkap LIKE %s OR COALESCE(t.keterangan, '') LIKE %s)"
                )
                like = f"%{kw}%"
                params.extend([like, like, like, like])

            sql += " ORDER BY t.tanggal DESC, t.id_transaksi DESC"
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    #Catat setoran atau penarikan simpanan dengan perhitungan saldo atomik.
    def insert_transaksi(self, id_anggota, id_petugas, jenis, kategori, nominal, keterangan="", tanggal=None):
        nom = float(nominal or 0)
        if nom <= 0:
            raise ValueError("Nominal transaksi harus lebih dari 0.")

        jns = jenis.strip().lower()
        kat = kategori.strip().lower()
        if jns not in ("setoran", "penarikan"):
            raise ValueError("Jenis transaksi tidak valid.")
        if kat not in ("pokok", "wajib", "sukarela"):
            raise ValueError("Kategori simpanan tidak valid.")

        tgl = tanggal or date.today().isoformat()

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT saldo_pokok, saldo_wajib, saldo_sukarela, saldo_total "
                "FROM v_saldo_anggota WHERE id_anggota = %s LIMIT 1",
                (int(id_anggota),),
            )
            saldo_row = cursor.fetchone()
            if not saldo_row:
                raise ValueError("Data anggota tidak ditemukan.")

            saldo_sebelum = float(saldo_row["saldo_total"] or 0)
            saldo_kat = float(saldo_row.get(f"saldo_{kat}", 0) or 0)

            if jns == "penarikan":
                if saldo_sebelum < nom:
                    raise ValueError("Total saldo simpanan anggota tidak mencukupi untuk penarikan ini.")
                if saldo_kat < nom:
                    raise ValueError(
                        f"Saldo simpanan {kat} tidak mencukupi (tersedia Rp {int(saldo_kat):,}).".replace(",", ".")
                    )
                saldo_sesudah = saldo_sebelum - nom
            else:
                saldo_sesudah = saldo_sebelum + nom

            cursor.execute(
                "INSERT INTO transaksi_simpanan "
                "(id_anggota, id_petugas, tanggal, jenis, kategori, nominal, saldo_sebelum, saldo_sesudah, keterangan) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    int(id_anggota),
                    int(id_petugas),
                    tgl,
                    jns,
                    kat,
                    nom,
                    saldo_sebelum,
                    saldo_sesudah,
                    keterangan.strip() or None,
                ),
            )
            id_trx = cursor.lastrowid
            set_kode_otomatis(cursor, "transaksi_simpanan", "id_transaksi", "kode_transaksi", id_trx, "TRX", 5)
            conn.commit()
            return id_trx
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    #Ambil riwayat transaksi gabungan milik anggota dari view v_riwayat_transaksi.
    def get_riwayat_anggota(self, id_anggota, tgl_dari=None, tgl_sampai=None, jenis="Semua Jenis Transaksi", keyword="", limit=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT id_anggota, tanggal, kode, jenis_transaksi, nominal, "
                "saldo_sebelum, saldo_sesudah, keterangan "
                "FROM v_riwayat_transaksi WHERE id_anggota = %s"
            )
            params = [int(id_anggota)]

            if tgl_dari:
                sql += " AND tanggal >= %s"
                params.append(tgl_dari)
            if tgl_sampai:
                sql += " AND tanggal <= %s"
                params.append(tgl_sampai)

            jns = str(jenis or "").strip()
            if jns and jns != "Semua Jenis Transaksi":
                sql += (
                    " AND CONVERT(jenis_transaksi USING utf8mb4) COLLATE utf8mb4_unicode_ci = "
                    "CONVERT(%s USING utf8mb4) COLLATE utf8mb4_unicode_ci"
                )
                params.append(jns)

            kw = str(keyword or "").strip()
            if kw:
                sql += (
                    " AND ("
                    "CONVERT(kode USING utf8mb4) COLLATE utf8mb4_unicode_ci LIKE "
                    "CONVERT(%s USING utf8mb4) COLLATE utf8mb4_unicode_ci OR "
                    "CONVERT(jenis_transaksi USING utf8mb4) COLLATE utf8mb4_unicode_ci LIKE "
                    "CONVERT(%s USING utf8mb4) COLLATE utf8mb4_unicode_ci OR "
                    "CONVERT(COALESCE(keterangan, '') USING utf8mb4) COLLATE utf8mb4_unicode_ci LIKE "
                    "CONVERT(%s USING utf8mb4) COLLATE utf8mb4_unicode_ci"
                    ")"
                )
                like = f"%{kw}%"
                params.extend([like, like, like])

            sql += " ORDER BY tanggal DESC, kode DESC"
            if limit:
                sql += " LIMIT %s"
                params.append(int(limit))

            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    #Hitung total setoran masuk, total penarikan, dan saldo simpanan anggota.
    def get_ringkasan_simpanan_anggota(self, id_anggota):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT "
                "COALESCE(SUM(CASE WHEN jenis = 'setoran' THEN nominal ELSE 0 END), 0) AS total_masuk, "
                "COALESCE(SUM(CASE WHEN jenis = 'penarikan' THEN nominal ELSE 0 END), 0) AS total_keluar "
                "FROM transaksi_simpanan WHERE id_anggota = %s",
                (int(id_anggota),),
            )
            trx = cursor.fetchone() or {"total_masuk": 0, "total_keluar": 0}
            cursor.execute(
                "SELECT COALESCE(saldo_total, 0) AS saldo_total FROM v_saldo_anggota WHERE id_anggota = %s",
                (int(id_anggota),),
            )
            saldo = cursor.fetchone() or {"saldo_total": 0}
            return {
                "total_masuk": float(trx["total_masuk"] or 0),
                "total_keluar": float(trx["total_keluar"] or 0),
                "saldo_total": float(saldo["saldo_total"] or 0),
            }
        finally:
            cursor.close()
            conn.close()
