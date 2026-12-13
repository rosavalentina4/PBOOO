from datetime import date
from model.connectiondb import get_connection, hash_password, set_kode_otomatis

#Model untuk tabel anggota beserta akun users dan saldo dari v_saldo_anggota.
class Anggota:

    #Ambil detail anggota lengkap berdasarkan id_user login.
    def get_by_user_id(self, id_user):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT a.id_anggota, a.kode_anggota, a.id_user, a.nik, a.no_hp, a.alamat, "
                "a.tgl_bergabung, a.status, u.nama_lengkap, u.username, "
                "COALESCE(v.saldo_pokok, 0) AS saldo_pokok, "
                "COALESCE(v.saldo_wajib, 0) AS saldo_wajib, "
                "COALESCE(v.saldo_sukarela, 0) AS saldo_sukarela, "
                "COALESCE(v.saldo_total, 0) AS saldo_total "
                "FROM anggota a "
                "JOIN users u ON u.id_user = a.id_user "
                "LEFT JOIN v_saldo_anggota v ON v.id_anggota = a.id_anggota "
                "WHERE a.id_user = %s LIMIT 1"
            )
            cursor.execute(sql, (int(id_user),))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    #Cari anggota berdasarkan kode_anggota (misal AGT-001) atau id_anggota angka.
    def get_by_kode_or_id(self, kode_or_id):
        teks = str(kode_or_id or "").strip().upper()
        if not teks:
            return None

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            base_sql = (
                "SELECT a.id_anggota, a.kode_anggota, a.id_user, a.nik, a.no_hp, a.alamat, "
                "a.tgl_bergabung, a.status, u.nama_lengkap, u.username, "
                "COALESCE(v.saldo_pokok, 0) AS saldo_pokok, "
                "COALESCE(v.saldo_wajib, 0) AS saldo_wajib, "
                "COALESCE(v.saldo_sukarela, 0) AS saldo_sukarela, "
                "COALESCE(v.saldo_total, 0) AS saldo_total "
                "FROM anggota a "
                "JOIN users u ON u.id_user = a.id_user "
                "LEFT JOIN v_saldo_anggota v ON v.id_anggota = a.id_anggota "
            )
            if teks.isdigit():
                cursor.execute(base_sql + "WHERE a.id_anggota = %s LIMIT 1", (int(teks),))
            else:
                cursor.execute(base_sql + "WHERE UPPER(a.kode_anggota) = %s LIMIT 1", (teks,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    #Ambil daftar seluruh anggota berstatus aktif beserta rincian saldo untuk dropdown.
    def get_daftar_aktif(self):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT a.id_anggota, a.kode_anggota, a.id_user, a.nik, a.no_hp, a.alamat, "
                "a.tgl_bergabung, a.status, u.nama_lengkap, u.username, "
                "COALESCE(v.saldo_pokok, 0) AS saldo_pokok, "
                "COALESCE(v.saldo_wajib, 0) AS saldo_wajib, "
                "COALESCE(v.saldo_sukarela, 0) AS saldo_sukarela, "
                "COALESCE(v.saldo_total, 0) AS saldo_total "
                "FROM anggota a "
                "JOIN users u ON u.id_user = a.id_user "
                "LEFT JOIN v_saldo_anggota v ON v.id_anggota = a.id_anggota "
                "WHERE a.status = 'aktif' "
                "ORDER BY a.id_anggota ASC"
            )
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    #Ambil data seluruh anggota untuk tabel Data Anggota Petugas.
    def select_data_tabel(self, keyword="", status="Semua Status"):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT a.id_anggota, a.kode_anggota, a.id_user, a.nik, u.nama_lengkap, "
                "a.no_hp, a.alamat, u.username, a.tgl_bergabung, a.status, "
                "COALESCE(v.saldo_pokok, 0) AS saldo_pokok, "
                "COALESCE(v.saldo_total, 0) AS saldo_total "
                "FROM anggota a "
                "JOIN users u ON u.id_user = a.id_user "
                "LEFT JOIN v_saldo_anggota v ON v.id_anggota = a.id_anggota "
                "WHERE 1=1"
            )
            params = []

            st = str(status or "").strip().lower()
            if st in ("aktif", "nonaktif"):
                sql += " AND a.status = %s"
                params.append(st)

            kw = str(keyword or "").strip()
            if kw:
                sql += (
                    " AND (a.kode_anggota LIKE %s OR a.nik LIKE %s OR u.nama_lengkap LIKE %s "
                    "OR a.no_hp LIKE %s OR u.username LIKE %s)"
                )
                like = f"%{kw}%"
                params.extend([like, like, like, like, like])

            sql += " ORDER BY a.id_anggota ASC"
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    #Buat akun user anggota, data anggota, dan setoran simpanan pokok awal jika > 0.
    def insert_data(self, nik, nama_lengkap, no_hp, alamat, username, password, simpanan_pokok, status, id_petugas):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT id_user FROM users WHERE username = %s", (username.strip(),))
            if cursor.fetchone():
                raise ValueError(f"Username '{username}' sudah digunakan.")

            cursor.execute("SELECT id_anggota FROM anggota WHERE nik = %s", (nik.strip(),))
            if cursor.fetchone():
                raise ValueError(f"NIK '{nik}' sudah terdaftar.")

            st = status.strip().lower()
            if st == "nonaktif":
                cursor.execute(
                    "SELECT COUNT(*) AS jml FROM angsuran g "
                    "JOIN pinjaman p ON p.id_pinjaman = g.id_pinjaman "
                    "WHERE p.id_anggota = %s AND g.status <> 'lunas'",
                    (int(id_anggota),),
                )
                if (cursor.fetchone() or {}).get("jml", 0) > 0:
                    raise ValueError(
                        "Anggota ini masih memiliki angsuran yang belum lunas sehingga tidak dapat dinonaktifkan."
                    )

            cursor.execute(
                "INSERT INTO users (nama_lengkap, username, password, role, status) "
                "VALUES (%s, %s, %s, 'anggota', %s)",
                (nama_lengkap.strip(), username.strip(), hash_password(password), st),
            )
            id_user = cursor.lastrowid

            hari_ini = date.today().isoformat()
            cursor.execute(
                "INSERT INTO anggota (id_user, nik, no_hp, alamat, tgl_bergabung, status) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (id_user, nik.strip(), no_hp.strip(), alamat.strip() or None, hari_ini, st),
            )
            id_anggota = cursor.lastrowid
            set_kode_otomatis(cursor, "anggota", "id_anggota", "kode_anggota", id_anggota, "AGT", 3)

            pokok = float(simpanan_pokok or 0)
            if pokok > 0:
                cursor.execute(
                    "INSERT INTO transaksi_simpanan "
                    "(id_anggota, id_petugas, tanggal, jenis, kategori, nominal, saldo_sebelum, saldo_sesudah, keterangan) "
                    "VALUES (%s, %s, %s, 'setoran', 'pokok', %s, 0, %s, 'Simpanan pokok awal')",
                    (id_anggota, int(id_petugas), hari_ini, pokok, pokok),
                )
                id_trx = cursor.lastrowid
                set_kode_otomatis(cursor, "transaksi_simpanan", "id_transaksi", "kode_transaksi", id_trx, "TRX", 5)

            conn.commit()
            return id_anggota
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    #Ubah profil anggota dan akun user terkait.
    def update_data(self, id_anggota, nik, nama_lengkap, no_hp, alamat, username, password, status):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT id_user FROM anggota WHERE id_anggota = %s", (int(id_anggota),))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Data anggota tidak ditemukan.")
            id_user = row["id_user"]

            cursor.execute(
                "SELECT id_user FROM users WHERE username = %s AND id_user <> %s",
                (username.strip(), id_user),
            )
            if cursor.fetchone():
                raise ValueError(f"Username '{username}' sudah digunakan.")

            cursor.execute(
                "SELECT id_anggota FROM anggota WHERE nik = %s AND id_anggota <> %s",
                (nik.strip(), int(id_anggota)),
            )
            if cursor.fetchone():
                raise ValueError(f"NIK '{nik}' sudah terdaftar pada anggota lain.")

            st = status.strip().lower()
            if st == "nonaktif":
                cursor.execute(
                    "SELECT COUNT(*) AS jml FROM angsuran g "
                    "JOIN pinjaman p ON p.id_pinjaman = g.id_pinjaman "
                    "WHERE p.id_anggota = %s AND g.status <> 'lunas'",
                    (int(id_anggota),),
                )
                if (cursor.fetchone() or {}).get("jml", 0) > 0:
                    raise ValueError(
                        "Anggota ini masih memiliki angsuran yang belum lunas sehingga tidak dapat dinonaktifkan."
                    )

            cursor.execute(
                "UPDATE anggota SET nik = %s, no_hp = %s, alamat = %s, status = %s WHERE id_anggota = %s",
                (nik.strip(), no_hp.strip(), alamat.strip() or None, st, int(id_anggota)),
            )

            if str(password or "").strip():
                cursor.execute(
                    "UPDATE users SET nama_lengkap = %s, username = %s, password = %s, status = %s WHERE id_user = %s",
                    (nama_lengkap.strip(), username.strip(), hash_password(password), st, id_user),
                )
            else:
                cursor.execute(
                    "UPDATE users SET nama_lengkap = %s, username = %s, status = %s WHERE id_user = %s",
                    (nama_lengkap.strip(), username.strip(), st, id_user),
                )

            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    #Hapus anggota beserta riwayat transaksi, pinjaman, dan akun user-nya.
    def delete_data(self, id_anggota):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            id_agt = int(id_anggota)
            cursor.execute(
                "SELECT COUNT(*) AS jml FROM angsuran g "
                "JOIN pinjaman p ON p.id_pinjaman = g.id_pinjaman "
                "WHERE p.id_anggota = %s AND g.status <> 'lunas'",
                (id_agt,),
            )
            if (cursor.fetchone() or {}).get("jml", 0) > 0:
                raise ValueError(
                    "Anggota ini masih memiliki angsuran yang belum lunas sehingga tidak dapat dihapus."
                )

            cursor.execute("SELECT id_user FROM anggota WHERE id_anggota = %s", (id_agt,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Data anggota tidak ditemukan.")
            id_user = row["id_user"]

            cursor.execute(
                "DELETE FROM angsuran WHERE id_pinjaman IN "
                "(SELECT id_pinjaman FROM pinjaman WHERE id_anggota = %s)",
                (id_agt,),
            )
            cursor.execute("DELETE FROM pinjaman WHERE id_anggota = %s", (id_agt,))
            cursor.execute("DELETE FROM pengajuan_pinjaman WHERE id_anggota = %s", (id_agt,))
            cursor.execute("DELETE FROM transaksi_simpanan WHERE id_anggota = %s", (id_agt,))
            cursor.execute("DELETE FROM anggota WHERE id_anggota = %s", (id_agt,))
            cursor.execute("DELETE FROM users WHERE id_user = %s", (id_user,))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    #Ambil rincian saldo simpanan anggota dari view v_saldo_anggota
    def get_saldo(self, id_anggota):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT saldo_pokok, saldo_wajib, saldo_sukarela, saldo_total "
                "FROM v_saldo_anggota WHERE id_anggota = %s LIMIT 1",
                (int(id_anggota),),
            )
            row = cursor.fetchone()
            return row or {
                "saldo_pokok": 0,
                "saldo_wajib": 0,
                "saldo_sukarela": 0,
                "saldo_total": 0,
            }
        finally:
            cursor.close()
            conn.close()

    #Ambil ringkasan lengkap anggota + jumlah pinjaman aktif untuk tombol Cek Verifikasi
    def get_ringkasan_cek_anggota(self, id_anggota):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT a.kode_anggota, u.nama_lengkap, a.nik, a.no_hp, a.alamat, "
                "a.tgl_bergabung, a.status, COALESCE(v.saldo_total, 0) AS saldo_total, "
                "(SELECT COUNT(*) FROM pinjaman p WHERE p.id_anggota = a.id_anggota AND p.status = 'aktif') AS jml_pinjaman_aktif, "
                "COALESCE((SELECT SUM(vp.sisa_angsuran) FROM v_status_pinjaman vp WHERE vp.id_anggota = a.id_anggota AND vp.status = 'aktif'), 0) AS total_sisa_pinjaman "
                "FROM anggota a "
                "JOIN users u ON u.id_user = a.id_user "
                "LEFT JOIN v_saldo_anggota v ON v.id_anggota = a.id_anggota "
                "WHERE a.id_anggota = %s LIMIT 1",
                (int(id_anggota),),
            )
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    #Cek apakah anggota masih memiliki angsuran yang belum lunas.
    def masih_punya_angsuran(self, id_anggota):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT COUNT(*) FROM angsuran g "
                "JOIN pinjaman p ON p.id_pinjaman = g.id_pinjaman "
                "WHERE p.id_anggota = %s AND g.status <> 'lunas'",
                (int(id_anggota),),
            )
            return cursor.fetchone()[0] > 0
        finally:
            cursor.close()
            conn.close()
