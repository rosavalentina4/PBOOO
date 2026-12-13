import calendar
from datetime import date, datetime
from model.connectiondb import get_connection, set_kode_otomatis

#Tambah jumlah_bulan ke objek date dengan aman (menjaga akhir bulan)
def _tambah_bulan(tgl_awal, jumlah_bulan):
    bulan_total = tgl_awal.month - 1 + jumlah_bulan
    tahun = tgl_awal.year + bulan_total // 12
    bulan = bulan_total % 12 + 1
    hari_maks = calendar.monthrange(tahun, bulan)[1]
    hari = min(tgl_awal.day, hari_maks)
    return date(tahun, bulan, hari)

MIN_PINJAMAN = 100000.0
MAX_PINJAMAN = 100000000.0


#Model untuk tabel pengajuan_pinjaman serta proses persetujuan menjadi pinjaman + jadwal angsuran
class PengajuanPinjaman:

    @staticmethod
    def _validasi_jumlah(jumlah):
        nom = float(jumlah or 0)
        if nom <= 0:
            raise ValueError("Jumlah pengajuan pinjaman tidak boleh 0 rupiah.")
        if nom < MIN_PINJAMAN or nom > MAX_PINJAMAN:
            raise ValueError("Jumlah pengajuan pinjaman minimal Rp 100.000 dan maksimal Rp 100.000.000.")
        return nom

    #Ambil daftar pengajuan pinjaman untuk Petugas atau Anggota tertentu
    def select_data_tabel(self, status="Semua Status", keyword="", id_anggota=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT pg.id_pengajuan, pg.kode_pengajuan, pg.id_anggota, a.kode_anggota, "
                "u.nama_lengkap AS nama_anggota, pg.id_parameter, pr.nama_parameter, "
                "pg.tanggal_pengajuan, pg.jumlah, pg.tenor, pg.suku_bunga, "
                "pg.est_angsuran, pg.est_total_kembali, pg.keperluan, pg.status, "
                "pg.id_petugas, pg.tanggal_verifikasi, pg.tanggal_mulai_angsuran, "
                "pg.catatan_petugas, pg.alasan_batal "
                "FROM pengajuan_pinjaman pg "
                "JOIN anggota a ON a.id_anggota = pg.id_anggota "
                "JOIN users u ON u.id_user = a.id_user "
                "JOIN parameter_pinjaman pr ON pr.id_parameter = pg.id_parameter "
                "WHERE 1=1"
            )
            params = []

            if id_anggota is not None:
                sql += " AND pg.id_anggota = %s"
                params.append(int(id_anggota))

            st = str(status or "").strip().lower()
            if st == "menunggu verifikasi":
                st = "menunggu"
            if st in ("menunggu", "disetujui", "ditolak", "dibatalkan"):
                sql += " AND pg.status = %s"
                params.append(st)

            kw = str(keyword or "").strip()
            if kw:
                sql += (
                    " AND (pg.kode_pengajuan LIKE %s OR u.nama_lengkap LIKE %s "
                    "OR a.kode_anggota LIKE %s OR pg.keperluan LIKE %s OR pr.nama_parameter LIKE %s)"
                )
                like = f"%{kw}%"
                params.extend([like, like, like, like, like])

            sql += " ORDER BY pg.tanggal_pengajuan DESC, pg.id_pengajuan DESC"
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    #Ambil satu pengajuan pinjaman lengkap berdasarkan id_pengajuan
    def get_by_id(self, id_pengajuan):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT pg.*, a.kode_anggota, u.nama_lengkap AS nama_anggota, "
                "pr.nama_parameter, pr.tarif_denda, pr.tenor_maks "
                "FROM pengajuan_pinjaman pg "
                "JOIN anggota a ON a.id_anggota = pg.id_anggota "
                "JOIN users u ON u.id_user = a.id_user "
                "JOIN parameter_pinjaman pr ON pr.id_parameter = pg.id_parameter "
                "WHERE pg.id_pengajuan = %s LIMIT 1"
            )
            cursor.execute(sql, (int(id_pengajuan),))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    #Ambil 1 pengajuan pinjaman terbaru milik anggota
    def get_terakhir_anggota(self, id_anggota):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT kode_pengajuan, status FROM pengajuan_pinjaman "
                "WHERE id_anggota = %s ORDER BY id_pengajuan DESC LIMIT 1",
                (int(id_anggota),),
            )
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    #Ajukan pinjaman baru dengan status awal menunggu
    def insert_data(self, id_anggota, id_parameter, tanggal_pengajuan, jumlah, tenor, suku_bunga, est_angsuran, est_total_kembali, keperluan):
        nom_pinjaman = self._validasi_jumlah(jumlah)
        conn = get_connection()
        cursor = conn.cursor()
        try:
            sql = (
                "INSERT INTO pengajuan_pinjaman "
                "(id_anggota, id_parameter, tanggal_pengajuan, jumlah, tenor, suku_bunga, "
                "est_angsuran, est_total_kembali, keperluan, status) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'menunggu')"
            )
            cursor.execute(
                sql,
                (
                    int(id_anggota),
                    int(id_parameter),
                    tanggal_pengajuan,
                    nom_pinjaman,
                    int(tenor),
                    float(suku_bunga),
                    float(est_angsuran),
                    float(est_total_kembali),
                    keperluan.strip(),
                ),
            )
            id_pengajuan = cursor.lastrowid
            set_kode_otomatis(cursor, "pengajuan_pinjaman", "id_pengajuan", "kode_pengajuan", id_pengajuan, "PGJ", 4)
            conn.commit()
            return id_pengajuan
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    #Ubah pengajuan pinjaman (hanya jika status masih menunggu)
    def update_data(self, id_pengajuan, id_parameter, jumlah, tenor, suku_bunga, est_angsuran, est_total_kembali, keperluan):
        nom_pinjaman = self._validasi_jumlah(jumlah)
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT status FROM pengajuan_pinjaman WHERE id_pengajuan = %s LIMIT 1 FOR UPDATE",
                (int(id_pengajuan),),
            )
            row = cursor.fetchone()
            if not row:
                raise ValueError("Data pengajuan tidak ditemukan.")
            if row[0] != "menunggu":
                raise ValueError("Pengajuan tidak dapat diubah karena status bukan lagi Menunggu.")

            sql = (
                "UPDATE pengajuan_pinjaman SET id_parameter = %s, jumlah = %s, tenor = %s, "
                "suku_bunga = %s, est_angsuran = %s, est_total_kembali = %s, keperluan = %s "
                "WHERE id_pengajuan = %s AND status = 'menunggu'"
            )
            cursor.execute(
                sql,
                (
                    int(id_parameter),
                    nom_pinjaman,
                    int(tenor),
                    float(suku_bunga),
                    float(est_angsuran),
                    float(est_total_kembali),
                    keperluan.strip(),
                    int(id_pengajuan),
                ),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    #Batalkan pengajuan pinjaman yang berstatus menunggu
    def batalkan_data(self, id_pengajuan, alasan_batal=""):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            sql = (
                "UPDATE pengajuan_pinjaman SET status = 'dibatalkan', alasan_batal = %s "
                "WHERE id_pengajuan = %s AND status = 'menunggu'"
            )
            cursor.execute(sql, (alasan_batal.strip() or None, int(id_pengajuan)))
            if cursor.rowcount == 0:
                raise ValueError("Hanya pengajuan berstatus Menunggu yang dapat dibatalkan.")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    #Setujui pengajuan, buat record pinjaman, dan generate jadwal angsuran bulanan
    def setujui_pengajuan(self, id_pengajuan, id_petugas, tanggal_mulai_angsuran, catatan_petugas=""):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT pg.*, pr.tarif_denda "
                "FROM pengajuan_pinjaman pg "
                "JOIN parameter_pinjaman pr ON pr.id_parameter = pg.id_parameter "
                "WHERE pg.id_pengajuan = %s LIMIT 1",
                (int(id_pengajuan),),
            )
            pg = cursor.fetchone()
            if not pg:
                raise ValueError("Data pengajuan tidak ditemukan.")
            if pg["status"] != "menunggu":
                raise ValueError("Hanya pengajuan berstatus Menunggu yang dapat disetujui.")

            if isinstance(tanggal_mulai_angsuran, str):
                tgl_mulai = datetime.strptime(tanggal_mulai_angsuran, "%Y-%m-%d").date()
            else:
                tgl_mulai = tanggal_mulai_angsuran

            hari_ini = date.today().isoformat()
            jumlah = float(pg["jumlah"])
            tenor = int(pg["tenor"])
            suku_bunga = float(pg["suku_bunga"])
            tarif_denda = float(pg["tarif_denda"])

            pokok_bln = round(jumlah / tenor, 2)
            bunga_bln = round(jumlah * (suku_bunga / 100.0), 2)
            angsuran_bln = round(pokok_bln + bunga_bln, 2)
            total_kewajiban = round(jumlah + (bunga_bln * tenor), 2)

            cursor.execute(
                "UPDATE pengajuan_pinjaman "
                "SET status = 'disetujui', id_petugas = %s, tanggal_verifikasi = %s, "
                "tanggal_mulai_angsuran = %s, catatan_petugas = %s "
                "WHERE id_pengajuan = %s",
                (
                    int(id_petugas),
                    hari_ini,
                    tgl_mulai.isoformat(),
                    catatan_petugas.strip() or None,
                    int(id_pengajuan),
                ),
            )

            cursor.execute(
                "INSERT INTO pinjaman "
                "(id_pengajuan, id_anggota, jumlah_pinjaman, tenor, suku_bunga, tarif_denda, "
                "angsuran_per_bulan, total_kewajiban, tanggal_cair, tanggal_mulai_angsuran, status) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'aktif')",
                (
                    int(id_pengajuan),
                    int(pg["id_anggota"]),
                    jumlah,
                    tenor,
                    suku_bunga,
                    tarif_denda,
                    angsuran_bln,
                    total_kewajiban,
                    hari_ini,
                    tgl_mulai.isoformat(),
                ),
            )
            id_pinjaman = cursor.lastrowid
            set_kode_otomatis(cursor, "pinjaman", "id_pinjaman", "kode_pinjaman", id_pinjaman, "PNJ", 4)

            sisa_pokok = jumlah
            for ke in range(1, tenor + 1):
                if ke == tenor:
                    pokok_ke = round(sisa_pokok, 2)
                else:
                    pokok_ke = pokok_bln
                    sisa_pokok = round(sisa_pokok - pokok_ke, 2)

                tgl_tempo = _tambah_bulan(tgl_mulai, ke - 1)
                cursor.execute(
                    "INSERT INTO angsuran "
                    "(id_pinjaman, angsuran_ke, tgl_jatuh_tempo, nominal_pokok, nominal_bunga, status) "
                    "VALUES (%s, %s, %s, %s, %s, 'belum_lunas')",
                    (id_pinjaman, ke, tgl_tempo.isoformat(), pokok_ke, bunga_bln),
                )
                id_angsuran = cursor.lastrowid
                set_kode_otomatis(cursor, "angsuran", "id_angsuran", "kode_angsuran", id_angsuran, "ANG", 5)

            conn.commit()
            return id_pinjaman
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    #Tolak pengajuan pinjaman berstatus menunggu beserta alasan penolakan
    def tolak_pengajuan(self, id_pengajuan, id_petugas, catatan_petugas):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            hari_ini = date.today().isoformat()
            cursor.execute(
                "UPDATE pengajuan_pinjaman "
                "SET status = 'ditolak', id_petugas = %s, tanggal_verifikasi = %s, catatan_petugas = %s "
                "WHERE id_pengajuan = %s AND status = 'menunggu'",
                (int(id_petugas), hari_ini, catatan_petugas.strip(), int(id_pengajuan)),
            )
            if cursor.rowcount == 0:
                raise ValueError("Hanya pengajuan berstatus Menunggu yang dapat ditolak.")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
