from model.connectiondb import get_connection

#Model untuk tabel angsuran (jadwal cicilan, hitung denda, dan pembayaran).
class Angsuran:
    
    #Ambil daftar angsuran lengkap untuk Petugas atau Anggota
    def select_data_tabel(self, status="Semua Status", keyword="", id_anggota=None, id_pinjaman=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT g.id_angsuran, g.kode_angsuran, g.id_pinjaman, p.kode_pinjaman, "
                "p.id_anggota, a.kode_anggota, u.nama_lengkap AS nama_anggota, "
                "COALESCE(pr.nama_parameter, '-') AS nama_parameter, "
                "p.tarif_denda, g.angsuran_ke, g.tgl_jatuh_tempo, "
                "g.nominal_pokok, g.nominal_bunga, g.hari_terlambat, g.nominal_denda, "
                "g.denda_dibayar, g.total_bayar, g.tanggal_bayar, g.status "
                "FROM angsuran g "
                "JOIN pinjaman p ON p.id_pinjaman = g.id_pinjaman "
                "JOIN anggota a ON a.id_anggota = p.id_anggota "
                "JOIN users u ON u.id_user = a.id_user "
                "LEFT JOIN pengajuan_pinjaman pg ON pg.id_pengajuan = p.id_pengajuan "
                "LEFT JOIN parameter_pinjaman pr ON pr.id_parameter = pg.id_parameter "
                "WHERE 1=1"
            )
            params = []

            if id_anggota is not None:
                sql += " AND p.id_anggota = %s"
                params.append(int(id_anggota))
            if id_pinjaman is not None:
                sql += " AND g.id_pinjaman = %s"
                params.append(int(id_pinjaman))

            st = str(status or "").strip().lower()
            if st in ("belum lunas", "belum bayar"):
                st = "belum_lunas"
            if st in ("belum_lunas", "lunas", "terlambat"):
                sql += " AND g.status = %s"
                params.append(st)

            kw = str(keyword or "").strip()
            if kw:
                sql += (
                    " AND (g.kode_angsuran LIKE %s OR p.kode_pinjaman LIKE %s "
                    "OR u.nama_lengkap LIKE %s OR a.kode_anggota LIKE %s)"
                )
                like = f"%{kw}%"
                params.extend([like, like, like, like])

            sql += " ORDER BY g.id_pinjaman ASC, g.angsuran_ke ASC"
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    #Ambil angsuran yang belum lunas milik anggota untuk dashboard
    def get_angsuran_berikutnya(self, id_anggota, limit=10):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT g.id_angsuran, p.kode_pinjaman, g.angsuran_ke, g.tgl_jatuh_tempo, "
                "(g.nominal_pokok + g.nominal_bunga + g.nominal_denda) AS nominal_total, "
                "g.status "
                "FROM angsuran g "
                "JOIN pinjaman p ON p.id_pinjaman = g.id_pinjaman "
                "WHERE p.id_anggota = %s AND g.status <> 'lunas' "
                "ORDER BY g.tgl_jatuh_tempo ASC, g.angsuran_ke ASC "
                "LIMIT %s"
            )
            cursor.execute(sql, (int(id_anggota), int(limit)))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def get_tarif_denda_by_pinjaman(self, kode_atau_id_pinjaman):
        #Cari data pinjaman & tarif denda berdasarkan kode_pinjaman (PNJ-0001) atau id_pinjaman.
        teks = str(kode_atau_id_pinjaman or "").strip().upper()
        if not teks:
            return None
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            base = (
                "SELECT p.id_pinjaman, p.kode_pinjaman, p.tarif_denda, u.nama_lengkap AS nama_anggota "
                "FROM pinjaman p "
                "JOIN anggota a ON a.id_anggota = p.id_anggota "
                "JOIN users u ON u.id_user = a.id_user "
            )
            if teks.isdigit():
                cursor.execute(base + "WHERE p.id_pinjaman = %s LIMIT 1", (int(teks),))
            else:
                cursor.execute(base + "WHERE UPPER(p.kode_pinjaman) = %s LIMIT 1", (teks,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    #Set pinjaman.status = 'lunas' jika semua angsuran lunas, selain itu 'aktif'
    def _sinkronkan_status_pinjaman(self, cursor, id_pinjaman):
        cursor.execute(
            "SELECT COUNT(*) AS total, "
            "SUM(CASE WHEN status = 'lunas' THEN 1 ELSE 0 END) AS jml_lunas "
            "FROM angsuran WHERE id_pinjaman = %s",
            (int(id_pinjaman),),
        )
        row = cursor.fetchone()
        total = int(row[0] or 0)
        jml_lunas = int(row[1] or 0)
        status_baru = "lunas" if (total > 0 and total == jml_lunas) else "aktif"
        cursor.execute(
            "UPDATE pinjaman SET status = %s WHERE id_pinjaman = %s",
            (status_baru, int(id_pinjaman)),
        )

    #Cek apakah ada angsuran sebelumnya (angsuran_ke lebih kecil) pada pinjaman yang sama yang belum lunas
    def get_angsuran_sebelumnya_belum_lunas(self, id_pinjaman, angsuran_ke):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT MIN(angsuran_ke) FROM angsuran "
                "WHERE id_pinjaman = %s AND angsuran_ke < %s AND status <> 'lunas'",
                (int(id_pinjaman), int(angsuran_ke)),
            )
            row = cursor.fetchone()
            return int(row[0]) if row and row[0] is not None else None
        finally:
            cursor.close()
            conn.close()

    #Catat pembayaran angsuran menjadi lunas dan sinkronkan status pinjaman
    def catat_bayar(self, id_angsuran, tanggal_bayar, nominal_pokok_bunga, hari_terlambat, nominal_denda, denda_dibayar, id_petugas):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT id_pinjaman, angsuran_ke, status FROM angsuran WHERE id_angsuran = %s",
                (int(id_angsuran),),
            )
            row = cursor.fetchone()
            if not row:
                raise ValueError("Data angsuran tidak ditemukan.")
            id_pinjaman, angsuran_ke, status_saat_ini = row[0], int(row[1]), str(row[2])
            if status_saat_ini == "lunas":
                raise ValueError("Angsuran ini sudah berstatus Lunas.")

            cursor.execute(
                "SELECT MIN(angsuran_ke) FROM angsuran "
                "WHERE id_pinjaman = %s AND angsuran_ke < %s AND status <> 'lunas'",
                (id_pinjaman, angsuran_ke),
            )
            sebelumnya = cursor.fetchone()
            if sebelumnya and sebelumnya[0] is not None:
                raise ValueError(
                    f"Angsuran ke-{angsuran_ke} belum dapat dibayar karena angsuran ke-{int(sebelumnya[0])} belum lunas."
                )

            denda_val = float(nominal_denda or 0)
            bayar_denda = 1 if denda_dibayar else 0
            total_bayar = float(nominal_pokok_bunga or 0) + (denda_val if bayar_denda else 0)

            sql = (
                "UPDATE angsuran SET tanggal_bayar = %s, hari_terlambat = %s, "
                "nominal_denda = %s, denda_dibayar = %s, total_bayar = %s, "
                "status = 'lunas', id_petugas = %s "
                "WHERE id_angsuran = %s"
            )
            cursor.execute(
                sql,
                (
                    tanggal_bayar,
                    int(hari_terlambat or 0),
                    denda_val,
                    bayar_denda,
                    total_bayar,
                    int(id_petugas),
                    int(id_angsuran),
                ),
            )
            self._sinkronkan_status_pinjaman(cursor, id_pinjaman)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    #Ubah data angsuran (misalnya koreksi denda atau status keterlambatan)
    def update_data(self, id_angsuran, angsuran_ke, tanggal_bayar, hari_terlambat, nominal_denda, denda_dibayar, total_bayar, status, id_petugas):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT id_pinjaman FROM angsuran WHERE id_angsuran = %s", (int(id_angsuran),))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Data angsuran tidak ditemukan.")
            id_pinjaman = row[0]

            st = status.strip().lower().replace(" ", "_")
            if st not in ("belum_lunas", "lunas", "terlambat"):
                st = "belum_lunas"

            tgl_bayar_val = tanggal_bayar if st == "lunas" else None
            total_bayar_val = float(total_bayar) if st == "lunas" else None

            sql = (
                "UPDATE angsuran SET angsuran_ke = %s, tanggal_bayar = %s, hari_terlambat = %s, "
                "nominal_denda = %s, denda_dibayar = %s, total_bayar = %s, status = %s, id_petugas = %s "
                "WHERE id_angsuran = %s"
            )
            cursor.execute(
                sql,
                (
                    int(angsuran_ke),
                    tgl_bayar_val,
                    int(hari_terlambat or 0),
                    float(nominal_denda or 0),
                    1 if denda_dibayar else 0,
                    total_bayar_val,
                    st,
                    int(id_petugas),
                    int(id_angsuran),
                ),
            )
            self._sinkronkan_status_pinjaman(cursor, id_pinjaman)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    #Hapus baris jadwal angsuran dan sinkronkan status pinjaman
    def delete_data(self, id_angsuran):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT id_pinjaman FROM angsuran WHERE id_angsuran = %s", (int(id_angsuran),))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Data angsuran tidak ditemukan.")
            id_pinjaman = row[0]

            cursor.execute("DELETE FROM angsuran WHERE id_angsuran = %s", (int(id_angsuran),))
            self._sinkronkan_status_pinjaman(cursor, id_pinjaman)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
