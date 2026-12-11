from model.connectiondb import get_connection

#Model untuk tabel pinjaman, ringkasan dashboard Admin/Petugas, dan laporan
class Pinjaman:
    
    #Ambil daftar pinjaman milik anggota beserta status sisa tagihan
    def get_pinjaman_anggota(self, id_anggota):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT p.id_pinjaman, p.kode_pinjaman, p.jumlah_pinjaman, p.tenor, "
                "p.suku_bunga, p.angsuran_per_bulan, p.total_kewajiban, p.tanggal_cair, "
                "p.status, COALESCE(v.sudah_dibayar, 0) AS sudah_dibayar, "
                "COALESCE(v.sisa_angsuran, 0) AS sisa_angsuran, "
                "COALESCE(v.denda_berjalan, 0) AS denda_berjalan "
                "FROM pinjaman p "
                "LEFT JOIN v_status_pinjaman v ON v.id_pinjaman = p.id_pinjaman "
                "WHERE p.id_anggota = %s "
                "ORDER BY p.id_pinjaman DESC"
            )
            cursor.execute(sql, (int(id_anggota),))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    #Hitung total kewajiban, sudah dibayar, dan sisa angsuran + denda anggota
    def get_ringkasan_kewajiban(self, id_anggota, id_pinjaman=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT COALESCE(SUM(total_kewajiban), 0) AS total_kewajiban, "
                "COALESCE(SUM(sudah_dibayar), 0) AS sudah_dibayar, "
                "COALESCE(SUM(sisa_angsuran), 0) AS sisa_angsuran, "
                "COALESCE(SUM(denda_berjalan), 0) AS denda_berjalan "
                "FROM v_status_pinjaman WHERE id_anggota = %s"
            )
            params = [int(id_anggota)]
            if id_pinjaman:
                sql += " AND id_pinjaman = %s"
                params.append(int(id_pinjaman))
            cursor.execute(sql, tuple(params))
            row = cursor.fetchone()
            return row or {
                "total_kewajiban": 0,
                "sudah_dibayar": 0,
                "sisa_angsuran": 0,
                "denda_berjalan": 0,
            }
        finally:
            cursor.close()
            conn.close()

    def get_dashboard_admin(self):
        #Ambil statistik kartu dan ringkasan aktivitas terbaru untuk Dashboard Admin.
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT COUNT(*) AS total FROM anggota WHERE status = 'aktif'")
            total_anggota = cursor.fetchone()["total"]

            cursor.execute("SELECT COALESCE(SUM(saldo_total), 0) AS total FROM v_saldo_anggota")
            total_simpanan = float(cursor.fetchone()["total"] or 0)

            cursor.execute("SELECT COALESCE(SUM(sisa_angsuran), 0) AS total FROM v_status_pinjaman WHERE status = 'aktif'")
            total_pinjaman = float(cursor.fetchone()["total"] or 0)

            cursor.execute(
                "SELECT COALESCE(SUM(total_bayar), 0) AS total FROM angsuran "
                "WHERE status = 'lunas' AND MONTH(tanggal_bayar) = MONTH(CURDATE()) "
                "AND YEAR(tanggal_bayar) = YEAR(CURDATE())"
            )
            total_angsuran = float(cursor.fetchone()["total"] or 0)

            sql_ringkasan = (
                "SELECT t.tanggal AS tanggal, "
                "t.kode_transaksi AS id_transaksi, "
                "CONCAT('Simpanan (', t.jenis, ' ', t.kategori, ')') AS kategori, "
                "u.nama_lengkap AS nama, t.nominal AS nominal, "
                "COALESCE(NULLIF(TRIM(t.keterangan), ''), '-') AS ket, "
                "'Tercatat' AS status "
                "FROM transaksi_simpanan t "
                "JOIN anggota a ON a.id_anggota = t.id_anggota "
                "JOIN users u ON u.id_user = a.id_user "
                "UNION ALL "
                "SELECT pg.tanggal_pengajuan AS tanggal, "
                "pg.kode_pengajuan AS id_transaksi, "
                "'Pengajuan Pinjaman' AS kategori, "
                "u.nama_lengkap AS nama, pg.jumlah AS nominal, "
                "COALESCE(NULLIF(TRIM(pg.keperluan), ''), '-') AS ket, "
                "pg.status AS status "
                "FROM pengajuan_pinjaman pg "
                "JOIN anggota a ON a.id_anggota = pg.id_anggota "
                "JOIN users u ON u.id_user = a.id_user "
                "UNION ALL "
                "SELECT g.tanggal_bayar AS tanggal, "
                "g.kode_angsuran AS id_transaksi, "
                "'Pembayaran Angsuran' AS kategori, "
                "u.nama_lengkap AS nama, g.total_bayar AS nominal, "
                "CONCAT(p.kode_pinjaman, ' (Angsuran ke-', g.angsuran_ke, ')') AS ket, "
                "g.status AS status "
                "FROM angsuran g "
                "JOIN pinjaman p ON p.id_pinjaman = g.id_pinjaman "
                "JOIN anggota a ON a.id_anggota = p.id_anggota "
                "JOIN users u ON u.id_user = a.id_user "
                "WHERE g.status = 'lunas' AND g.tanggal_bayar IS NOT NULL "
                "ORDER BY tanggal DESC LIMIT 20"
            )
            cursor.execute(sql_ringkasan)
            ringkasan = cursor.fetchall()

            return {
                "total_anggota": total_anggota,
                "total_simpanan": total_simpanan,
                "total_pinjaman": total_pinjaman,
                "total_angsuran": total_angsuran,
                "ringkasan": ringkasan,
            }
        finally:
            cursor.close()
            conn.close()

    def get_dashboard_petugas(self):
        #Ambil statistik kartu dan ringkasan operasional terbaru untuk Dashboard Petugas.
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT COUNT(*) AS total FROM anggota WHERE status = 'aktif'")
            total_anggota = cursor.fetchone()["total"]

            cursor.execute("SELECT COUNT(*) AS total FROM pengajuan_pinjaman WHERE status = 'menunggu'")
            pengajuan_pending = cursor.fetchone()["total"]

            cursor.execute(
                "SELECT COALESCE(SUM(nominal), 0) AS total FROM transaksi_simpanan WHERE tanggal = CURDATE()"
            )
            simpanan_hari_ini = float(cursor.fetchone()["total"] or 0)

            cursor.execute(
                "SELECT COUNT(*) AS total FROM angsuran "
                "WHERE status IN ('belum_lunas', 'terlambat') AND tgl_jatuh_tempo <= CURDATE()"
            )
            angsuran_jatuh_tempo = cursor.fetchone()["total"]

            sql_ringkasan = (
                "SELECT pg.tanggal_pengajuan AS tanggal, 'Pengajuan Pinjaman' AS jenis, "
                "a.kode_anggota AS kode_anggota, u.nama_lengkap AS nama, "
                "pg.jumlah AS nominal, UPPER(pg.status) AS status "
                "FROM pengajuan_pinjaman pg "
                "JOIN anggota a ON a.id_anggota = pg.id_anggota "
                "JOIN users u ON u.id_user = a.id_user "
                "UNION ALL "
                "SELECT t.tanggal AS tanggal, "
                "CONCAT(UPPER(LEFT(t.jenis,1)), SUBSTRING(t.jenis,2), ' ', t.kategori) AS jenis, "
                "a.kode_anggota AS kode_anggota, u.nama_lengkap AS nama, "
                "t.nominal AS nominal, 'TERCATAT' AS status "
                "FROM transaksi_simpanan t "
                "JOIN anggota a ON a.id_anggota = t.id_anggota "
                "JOIN users u ON u.id_user = a.id_user "
                "UNION ALL "
                "SELECT g.tgl_jatuh_tempo AS tanggal, "
                "CONCAT('Angsuran ke-', g.angsuran_ke) AS jenis, "
                "a.kode_anggota AS kode_anggota, u.nama_lengkap AS nama, "
                "(g.nominal_pokok + g.nominal_bunga + g.nominal_denda) AS nominal, "
                "UPPER(REPLACE(g.status, '_', ' ')) AS status "
                "FROM angsuran g "
                "JOIN pinjaman p ON p.id_pinjaman = g.id_pinjaman "
                "JOIN anggota a ON a.id_anggota = p.id_anggota "
                "JOIN users u ON u.id_user = a.id_user "
                "ORDER BY tanggal DESC LIMIT 20"
            )
            cursor.execute(sql_ringkasan)
            ringkasan = cursor.fetchall()

            return {
                "total_anggota": total_anggota,
                "pengajuan_pending": pengajuan_pending,
                "simpanan_hari_ini": simpanan_hari_ini,
                "angsuran_jatuh_tempo": angsuran_jatuh_tempo,
                "ringkasan": ringkasan,
            }
        finally:
            cursor.close()
            conn.close()

    def get_laporan(self, tipe_index, tgl_dari, tgl_sampai):
        #Ambil data laporan Admin sesuai indeks tipe laporan di ui/laporan_kolom.py.
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            if tipe_index == 0:
                # 0: ["No", "Tgl Daftar", "ID Anggota", "Nama Anggota", "NIK", "No. HP", "Saldo", "Status"]
                sql = (
                    "SELECT a.tgl_bergabung, a.kode_anggota, u.nama_lengkap, a.nik, a.no_hp, "
                    "COALESCE(v.saldo_total, 0) AS saldo, a.status "
                    "FROM anggota a "
                    "JOIN users u ON u.id_user = a.id_user "
                    "LEFT JOIN v_saldo_anggota v ON v.id_anggota = a.id_anggota "
                    "WHERE a.tgl_bergabung BETWEEN %s AND %s "
                    "ORDER BY a.tgl_bergabung ASC, a.id_anggota ASC"
                )
                cursor.execute(sql, (tgl_dari, tgl_sampai))
                rows = cursor.fetchall()
                total_nominal = sum(float(r["saldo"] or 0) for r in rows)
                return rows, total_nominal

            if tipe_index == 1:
                # 1: ["No", "Tanggal", "ID Transaksi", "Nama Anggota", "Jenis", "Nominal", "Saldo Akhir", "Petugas"]
                sql = (
                    "SELECT t.tanggal, t.kode_transaksi, ua.nama_lengkap AS nama_anggota, "
                    "CONCAT(t.jenis, ' (', t.kategori, ')') AS jenis, "
                    "t.nominal, t.saldo_sesudah, up.nama_lengkap AS petugas "
                    "FROM transaksi_simpanan t "
                    "JOIN anggota a ON a.id_anggota = t.id_anggota "
                    "JOIN users ua ON ua.id_user = a.id_user "
                    "JOIN users up ON up.id_user = t.id_petugas "
                    "WHERE t.tanggal BETWEEN %s AND %s "
                    "ORDER BY t.tanggal ASC, t.id_transaksi ASC"
                )
                cursor.execute(sql, (tgl_dari, tgl_sampai))
                rows = cursor.fetchall()
                total_nominal = sum(float(r["nominal"] or 0) for r in rows)
                return rows, total_nominal

            if tipe_index == 2:
                # 2: ["No", "Tgl Pengajuan", "ID Pinjaman", "Nama Anggota", "Nominal", "Tenor", "Bunga (%)", "Status"]
                sql = (
                    "SELECT pg.tanggal_pengajuan, "
                    "COALESCE(p.kode_pinjaman, pg.kode_pengajuan) AS kode, "
                    "u.nama_lengkap AS nama_anggota, pg.jumlah AS nominal, "
                    "pg.tenor, pg.suku_bunga, "
                    "COALESCE(p.status, pg.status) AS status "
                    "FROM pengajuan_pinjaman pg "
                    "JOIN anggota a ON a.id_anggota = pg.id_anggota "
                    "JOIN users u ON u.id_user = a.id_user "
                    "LEFT JOIN pinjaman p ON p.id_pengajuan = pg.id_pengajuan "
                    "WHERE pg.tanggal_pengajuan BETWEEN %s AND %s "
                    "ORDER BY pg.tanggal_pengajuan ASC, pg.id_pengajuan ASC"
                )
                cursor.execute(sql, (tgl_dari, tgl_sampai))
                rows = cursor.fetchall()
                total_nominal = sum(float(r["nominal"] or 0) for r in rows)
                return rows, total_nominal

            # 3: ["No", "Jatuh Tempo", "ID Angsuran", "Nama Anggota", "Angsuran Ke-", "Total", "Denda", "Status"]
            sql = (
                "SELECT g.tgl_jatuh_tempo, g.kode_angsuran, u.nama_lengkap AS nama_anggota, "
                "g.angsuran_ke, "
                "COALESCE(g.total_bayar, g.nominal_pokok + g.nominal_bunga + g.nominal_denda) AS total, "
                "g.nominal_denda, g.status "
                "FROM angsuran g "
                "JOIN pinjaman p ON p.id_pinjaman = g.id_pinjaman "
                "JOIN anggota a ON a.id_anggota = p.id_anggota "
                "JOIN users u ON u.id_user = a.id_user "
                "WHERE g.tgl_jatuh_tempo BETWEEN %s AND %s "
                "ORDER BY g.tgl_jatuh_tempo ASC, g.id_angsuran ASC"
            )
            cursor.execute(sql, (tgl_dari, tgl_sampai))
            rows = cursor.fetchall()
            total_nominal = sum(float(r["total"] or 0) for r in rows)
            return rows, total_nominal
        finally:
            cursor.close()
            conn.close()
