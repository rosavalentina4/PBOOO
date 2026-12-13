import re

from model.connectiondb import get_connection

#Hasilkan kode_kategori singkat dari nama parameter simpanan
def _buat_kode_kategori(nama):
    teks = str(nama or "").strip().lower()
    if teks.startswith("simpanan "):
        teks = teks[len("simpanan "):].strip()
    kode = re.sub(r"[^a-z0-9]+", "_", teks).strip("_")
    return kode[:50] or "simpanan"

#Model untuk tabel parameter_simpanan (Kelola Simpanan Admin & aturan tempo/denda)
class ParameterSimpanan:

    _schema_checked = False

    @classmethod
    def ensure_schema(cls):
        """Pastikan tabel parameter_simpanan, kolom denda, dan view terkait tersedia di DB."""
        if cls._schema_checked:
            return
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS `parameter_simpanan` (
                  `id_parameter` int(10) UNSIGNED NOT NULL AUTO_INCREMENT,
                  `nama_parameter` varchar(100) NOT NULL,
                  `kode_kategori` varchar(50) NOT NULL,
                  `tipe_nominal` enum('bebas','tetap') NOT NULL DEFAULT 'bebas',
                  `nominal_minimal` decimal(15,2) NOT NULL DEFAULT 0.00,
                  `punya_tempo` tinyint(1) NOT NULL DEFAULT 0,
                  `nominal_denda` decimal(15,2) NOT NULL DEFAULT 0.00,
                  `status` enum('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
                  `keterangan` text DEFAULT NULL,
                  PRIMARY KEY (`id_parameter`),
                  UNIQUE KEY `uq_param_simpanan_nama` (`nama_parameter`),
                  UNIQUE KEY `uq_param_simpanan_kode` (`kode_kategori`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
                """
            )

            cursor.execute(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'parameter_simpanan' AND COLUMN_NAME = 'tipe_nominal'"
            )
            if cursor.fetchone()[0] == 0:
                cursor.execute(
                    "ALTER TABLE `parameter_simpanan` "
                    "ADD COLUMN `tipe_nominal` enum('bebas','tetap') NOT NULL DEFAULT 'bebas' AFTER `kode_kategori`, "
                    "ADD COLUMN `nominal_minimal` decimal(15,2) NOT NULL DEFAULT 0.00 AFTER `tipe_nominal`"
                )
                cursor.execute(
                    "UPDATE parameter_simpanan SET tipe_nominal = 'tetap', nominal_minimal = 50000.00 "
                    "WHERE kode_kategori IN ('pokok', 'wajib')"
                )

            cursor.execute("SELECT COUNT(*) FROM parameter_simpanan")
            if cursor.fetchone()[0] == 0:
                cursor.executemany(
                    "INSERT INTO parameter_simpanan "
                    "(nama_parameter, kode_kategori, tipe_nominal, nominal_minimal, punya_tempo, nominal_denda, status, keterangan) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                    [
                        ("Simpanan Pokok", "pokok", "tetap", 50000.00, 0, 0.00, "aktif", "Simpanan pokok awal saat pendaftaran anggota"),
                        ("Simpanan Wajib", "wajib", "tetap", 50000.00, 1, 5000.00, "aktif", "Simpanan wajib bulanan (tempo akhir bulan berjalan)"),
                        ("Simpanan Sukarela", "sukarela", "bebas", 0.00, 0, 0.00, "aktif", "Simpanan sukarela anggota tanpa tempo dan denda"),
                    ],
                )

            cursor.execute(
                "SELECT DATA_TYPE FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'transaksi_simpanan' AND COLUMN_NAME = 'kategori'"
            )
            col_kat = cursor.fetchone()
            if col_kat and str(col_kat[0]).lower() == "enum":
                cursor.execute(
                    "ALTER TABLE `transaksi_simpanan` MODIFY COLUMN `kategori` varchar(50) NOT NULL"
                )

            cursor.execute(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'transaksi_simpanan' AND COLUMN_NAME = 'denda'"
            )
            if cursor.fetchone()[0] == 0:
                cursor.execute(
                    "ALTER TABLE `transaksi_simpanan` "
                    "ADD COLUMN `denda` decimal(15,2) NOT NULL DEFAULT 0.00 AFTER `nominal`"
                )

            cursor.execute(
                """
                CREATE OR REPLACE SQL SECURITY INVOKER VIEW `v_saldo_anggota` AS
                SELECT
                  `a`.`id_anggota` AS `id_anggota`,
                  `a`.`kode_anggota` AS `kode_anggota`,
                  `u`.`nama_lengkap` AS `nama_lengkap`,
                  COALESCE(SUM(CASE WHEN `t`.`kategori` = 'pokok' THEN IF(`t`.`jenis` = 'setoran', (`t`.`nominal` - COALESCE(`t`.`denda`, 0)), -`t`.`nominal`) END), 0) AS `saldo_pokok`,
                  COALESCE(SUM(CASE WHEN `t`.`kategori` = 'wajib' THEN IF(`t`.`jenis` = 'setoran', (`t`.`nominal` - COALESCE(`t`.`denda`, 0)), -`t`.`nominal`) END), 0) AS `saldo_wajib`,
                  COALESCE(SUM(CASE WHEN `t`.`kategori` = 'sukarela' THEN IF(`t`.`jenis` = 'setoran', (`t`.`nominal` - COALESCE(`t`.`denda`, 0)), -`t`.`nominal`) END), 0) AS `saldo_sukarela`,
                  COALESCE(SUM(IF(`t`.`jenis` = 'setoran', (`t`.`nominal` - COALESCE(`t`.`denda`, 0)), -`t`.`nominal`)), 0) AS `saldo_total`
                FROM `anggota` `a`
                JOIN `users` `u` ON `u`.`id_user` = `a`.`id_user`
                LEFT JOIN `transaksi_simpanan` `t` ON `t`.`id_anggota` = `a`.`id_anggota`
                GROUP BY `a`.`id_anggota`, `a`.`kode_anggota`, `u`.`nama_lengkap`
                """
            )

            cursor.execute(
                """
                CREATE OR REPLACE SQL SECURITY INVOKER VIEW `v_riwayat_transaksi` AS
                SELECT
                  `t`.`id_anggota` AS `id_anggota`,
                  `t`.`tanggal` AS `tanggal`,
                  `t`.`kode_transaksi` AS `kode`,
                  CASE
                    WHEN `t`.`jenis` = 'penarikan' THEN 'Penarikan Simpanan'
                    WHEN `t`.`kategori` = 'pokok' THEN 'Simpanan Pokok'
                    WHEN `t`.`kategori` = 'wajib' THEN 'Simpanan Wajib'
                    WHEN `t`.`kategori` = 'sukarela' THEN 'Simpanan Sukarela'
                    ELSE COALESCE(`ps`.`nama_parameter`, CONCAT('Simpanan ', `t`.`kategori`))
                  END AS `jenis_transaksi`,
                  `t`.`nominal` AS `nominal`,
                  `t`.`saldo_sebelum` AS `saldo_sebelum`,
                  `t`.`saldo_sesudah` AS `saldo_sesudah`,
                  `t`.`keterangan` AS `keterangan`
                FROM `transaksi_simpanan` `t`
                LEFT JOIN `parameter_simpanan` `ps` ON `ps`.`kode_kategori` = `t`.`kategori`
                UNION ALL
                SELECT
                  `p`.`id_anggota` AS `id_anggota`,
                  `p`.`tanggal_cair` AS `tanggal`,
                  `p`.`kode_pinjaman` AS `kode`,
                  'Pencairan Pinjaman' AS `jenis_transaksi`,
                  `p`.`jumlah_pinjaman` AS `nominal`,
                  NULL AS `saldo_sebelum`,
                  NULL AS `saldo_sesudah`,
                  CONCAT('Pencairan pinjaman ', `p`.`kode_pinjaman`) AS `keterangan`
                FROM `pinjaman` `p`
                UNION ALL
                SELECT
                  `p`.`id_anggota` AS `id_anggota`,
                  `g`.`tanggal_bayar` AS `tanggal`,
                  `g`.`kode_angsuran` AS `kode`,
                  'Pembayaran Angsuran' AS `jenis_transaksi`,
                  (`g`.`nominal_pokok` + `g`.`nominal_bunga`) AS `nominal`,
                  NULL AS `saldo_sebelum`,
                  NULL AS `saldo_sesudah`,
                  CONCAT('Angsuran ke-', `g`.`angsuran_ke`, ' ', `p`.`kode_pinjaman`) AS `keterangan`
                FROM `angsuran` `g`
                JOIN `pinjaman` `p` ON `p`.`id_pinjaman` = `g`.`id_pinjaman`
                WHERE `g`.`tanggal_bayar` IS NOT NULL
                UNION ALL
                SELECT
                  `p`.`id_anggota` AS `id_anggota`,
                  `g`.`tanggal_bayar` AS `tanggal`,
                  `g`.`kode_angsuran` AS `kode`,
                  'Pembayaran Denda' AS `jenis_transaksi`,
                  `g`.`nominal_denda` AS `nominal`,
                  NULL AS `saldo_sebelum`,
                  NULL AS `saldo_sesudah`,
                  CONCAT('Denda angsuran ke-', `g`.`angsuran_ke`, ' ', `p`.`kode_pinjaman`) AS `keterangan`
                FROM `angsuran` `g`
                JOIN `pinjaman` `p` ON `p`.`id_pinjaman` = `g`.`id_pinjaman`
                WHERE `g`.`tanggal_bayar` IS NOT NULL
                  AND `g`.`denda_dibayar` = 1
                  AND `g`.`nominal_denda` > 0
                """
            )

            conn.commit()
            cls._schema_checked = True
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def select_data_tabel(self, keyword=""):
        self.ensure_schema()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT id_parameter, nama_parameter, kode_kategori, tipe_nominal, nominal_minimal, "
                "punya_tempo, nominal_denda, status, keterangan "
                "FROM parameter_simpanan"
            )
            params = []
            kw = str(keyword or "").strip()
            if kw:
                sql += (
                    " WHERE nama_parameter LIKE %s OR kode_kategori LIKE %s "
                    "OR CAST(id_parameter AS CHAR) LIKE %s"
                )
                like = f"%{kw}%"
                params.extend([like, like, like])
            sql += " ORDER BY id_parameter ASC"
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def get_aktif(self, include_pokok=True):
        self.ensure_schema()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT id_parameter, nama_parameter, kode_kategori, tipe_nominal, nominal_minimal, "
                "punya_tempo, nominal_denda, status, keterangan "
                "FROM parameter_simpanan WHERE status = 'aktif'"
            )
            if not include_pokok:
                sql += " AND kode_kategori <> 'pokok'"
            sql += " ORDER BY id_parameter ASC"
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def get_semua(self):
        self.ensure_schema()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id_parameter, nama_parameter, kode_kategori, tipe_nominal, nominal_minimal, "
                "punya_tempo, nominal_denda, status, keterangan "
                "FROM parameter_simpanan ORDER BY id_parameter ASC"
            )
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def get_by_kode(self, kode_kategori):
        self.ensure_schema()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id_parameter, nama_parameter, kode_kategori, tipe_nominal, nominal_minimal, "
                "punya_tempo, nominal_denda, status, keterangan "
                "FROM parameter_simpanan WHERE kode_kategori = %s LIMIT 1",
                (str(kode_kategori or "").strip().lower(),),
            )
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    def insert_data(self, nama_parameter, punya_tempo, nominal_denda, status="aktif", keterangan="", tipe_nominal="bebas", nominal_minimal=0.0):
        self.ensure_schema()
        nama = str(nama_parameter or "").strip()
        if not nama:
            raise ValueError("Nama parameter simpanan tidak boleh kosong.")
        kode = _buat_kode_kategori(nama)
        tipe = str(tipe_nominal or "bebas").strip().lower()
        if tipe not in ("bebas", "tetap"):
            tipe = "bebas"
        nom_min = float(nominal_minimal or 0)
        if nom_min < 0:
            raise ValueError("Nominal minimal tidak boleh negatif.")
        st = str(status or "aktif").strip().lower()
        if st not in ("aktif", "nonaktif"):
            st = "aktif"

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT id_parameter FROM parameter_simpanan WHERE nama_parameter = %s OR kode_kategori = %s",
                (nama, kode),
            )
            if cursor.fetchone():
                raise ValueError(f"Nama simpanan '{nama}' sudah ada.")

            cursor.execute(
                "INSERT INTO parameter_simpanan "
                "(nama_parameter, kode_kategori, tipe_nominal, nominal_minimal, punya_tempo, nominal_denda, status, keterangan) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    nama,
                    kode,
                    tipe,
                    nom_min,
                    1 if punya_tempo else 0,
                    float(nominal_denda or 0),
                    st,
                    str(keterangan or "").strip() or None,
                ),
            )
            conn.commit()
            return cursor.lastrowid
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def update_data(self, id_parameter, nama_parameter, punya_tempo, nominal_denda, status, keterangan="", tipe_nominal="bebas", nominal_minimal=0.0):
        self.ensure_schema()
        nama = str(nama_parameter or "").strip()
        if not nama:
            raise ValueError("Nama parameter simpanan tidak boleh kosong.")
        tipe = str(tipe_nominal or "bebas").strip().lower()
        if tipe not in ("bebas", "tetap"):
            tipe = "bebas"
        nom_min = float(nominal_minimal or 0)
        if nom_min < 0:
            raise ValueError("Nominal minimal tidak boleh negatif.")
        st = str(status or "aktif").strip().lower()
        if st not in ("aktif", "nonaktif"):
            st = "aktif"

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT id_parameter FROM parameter_simpanan WHERE nama_parameter = %s AND id_parameter <> %s",
                (nama, int(id_parameter)),
            )
            if cursor.fetchone():
                raise ValueError(f"Nama simpanan '{nama}' sudah digunakan.")

            cursor.execute(
                "UPDATE parameter_simpanan SET nama_parameter = %s, tipe_nominal = %s, nominal_minimal = %s, "
                "punya_tempo = %s, nominal_denda = %s, status = %s, keterangan = %s WHERE id_parameter = %s",
                (
                    nama,
                    tipe,
                    nom_min,
                    1 if punya_tempo else 0,
                    float(nominal_denda or 0),
                    st,
                    str(keterangan or "").strip() or None,
                    int(id_parameter),
                ),
            )
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def set_status(self, id_parameter, status):
        self.ensure_schema()
        st = str(status or "").strip().lower()
        if st not in ("aktif", "nonaktif"):
            raise ValueError("Status tidak valid.")
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE parameter_simpanan SET status = %s WHERE id_parameter = %s",
                (st, int(id_parameter)),
            )
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def _cek_keterkaitan_hapus(self, cursor, id_parameter):
        cursor.execute(
            "SELECT id_parameter, nama_parameter, kode_kategori "
            "FROM parameter_simpanan WHERE id_parameter = %s",
            (int(id_parameter),),
        )
        row = cursor.fetchone()
        if not row:
            return False, "Parameter simpanan tidak ditemukan."

        _, nama, kode = row
        kode_kat = str(kode or "").strip().lower()
        cursor.execute(
            "SELECT COUNT(*) AS jml_trx, "
            "COALESCE(SUM(IF(jenis = 'setoran', nominal - COALESCE(denda, 0), -nominal)), 0) AS saldo "
            "FROM transaksi_simpanan WHERE LOWER(kategori) = %s",
            (kode_kat,),
        )
        trx_row = cursor.fetchone()
        jml_trx = int((trx_row or (0, 0))[0] or 0)
        saldo = float((trx_row or (0, 0))[1] or 0)

        if jml_trx > 0 and abs(saldo) > 0:
            return (
                False,
                f"Parameter '{nama}' tidak dapat dihapus karena sudah digunakan pada {jml_trx} "
                "transaksi dan masih memiliki saldo simpanan.",
            )
        if jml_trx > 0:
            return (
                False,
                f"Parameter '{nama}' tidak dapat dihapus karena sudah pernah digunakan atau "
                f"memiliki keterkaitan dengan {jml_trx} data transaksi.",
            )
        if abs(saldo) > 0:
            return (
                False,
                f"Parameter '{nama}' tidak dapat dihapus karena masih memiliki saldo simpanan.",
            )
        return True, ""

    def cek_bisa_hapus(self, id_parameter):
        self.ensure_schema()
        conn = get_connection()
        cursor = conn.cursor()
        try:
            return self._cek_keterkaitan_hapus(cursor, id_parameter)
        finally:
            cursor.close()
            conn.close()

    def delete_data(self, id_parameter):
        self.ensure_schema()
        conn = get_connection()
        cursor = conn.cursor()
        try:
            bisa_hapus, alasan = self._cek_keterkaitan_hapus(cursor, id_parameter)
            if not bisa_hapus:
                raise ValueError(alasan)

            cursor.execute(
                "DELETE FROM parameter_simpanan WHERE id_parameter = %s",
                (int(id_parameter),),
            )
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
