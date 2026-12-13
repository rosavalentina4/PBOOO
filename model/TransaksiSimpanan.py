import calendar
from datetime import date, datetime
from model.connectiondb import get_connection, set_kode_otomatis
from model.ParameterSimpanan import ParameterSimpanan


def _to_date_obj(val):
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    return datetime.strptime(str(val).strip()[:10], "%Y-%m-%d").date()


def _akhir_bulan(tahun, bulan):
    hari_akhir = calendar.monthrange(tahun, bulan)[1]
    return date(tahun, bulan, hari_akhir)


def _tambah_bulan(tahun, bulan, delta):
    total = (tahun * 12 + (bulan - 1)) + delta
    return total // 12, (total % 12) + 1


#Model untuk tabel transaksi_simpanan dan view v_riwayat_transaksi.
class TransaksiSimpanan:

    #Ambil riwayat transaksi simpanan untuk Admin & Petugas.
    def select_data_tabel(self, tgl_dari=None, tgl_sampai=None, jenis="Semua Jenis", kategori="Semua Kategori", keyword=""):
        ParameterSimpanan.ensure_schema()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT t.id_transaksi, t.kode_transaksi, t.tanggal, t.id_anggota, "
                "a.kode_anggota, ua.nama_lengkap AS nama_anggota, "
                "t.jenis, t.kategori, COALESCE(ps.nama_parameter, t.kategori) AS nama_kategori, "
                "t.nominal, COALESCE(t.denda, 0) AS denda, t.saldo_sebelum, t.saldo_sesudah, "
                "up.nama_lengkap AS nama_petugas, t.keterangan "
                "FROM transaksi_simpanan t "
                "JOIN anggota a ON a.id_anggota = t.id_anggota "
                "JOIN users ua ON ua.id_user = a.id_user "
                "JOIN users up ON up.id_user = t.id_petugas "
                "LEFT JOIN parameter_simpanan ps ON ps.kode_kategori = t.kategori "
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

            kat = str(kategori or "").strip().lower()
            if kat and not kat.startswith("semua"):
                sql += " AND (t.kategori = %s OR LOWER(COALESCE(ps.nama_parameter, '')) = %s)"
                params.extend([kat, kat])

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

    #Hitung denda keterlambatan otomatis untuk setoran simpanan yang memiliki tempo.
    def hitung_denda_setoran(self, id_anggota, kode_kategori, tanggal_bayar=None):
        ParameterSimpanan.ensure_schema()
        kat = str(kode_kategori or "").strip().lower()
        if not id_anggota or not kat:
            return 0.0
        param = ParameterSimpanan().get_by_kode(kat)
        if not param or not param.get("punya_tempo") or float(param.get("nominal_denda") or 0) <= 0:
            return 0.0

        tgl_bayar = _to_date_obj(tanggal_bayar or date.today())
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT tgl_bergabung FROM anggota WHERE id_anggota = %s LIMIT 1",
                (int(id_anggota),),
            )
            agt = cursor.fetchone()
            if not agt or not agt.get("tgl_bergabung"):
                return 0.0
            tgl_gabung = _to_date_obj(agt["tgl_bergabung"])

            cursor.execute(
                "SELECT DISTINCT YEAR(tanggal) AS thn, MONTH(tanggal) AS bln "
                "FROM transaksi_simpanan "
                "WHERE id_anggota = %s AND jenis = 'setoran' AND kategori = %s",
                (int(id_anggota), kat),
            )
            bulan_lunas = {(int(r["thn"]), int(r["bln"])) for r in cursor.fetchall()}

            y, m = tgl_gabung.year, tgl_gabung.month
            target_ym = (tgl_bayar.year, tgl_bayar.month)
            while (y, m) < target_ym:
                if (y, m) not in bulan_lunas:
                    return float(param["nominal_denda"])
                y, m = _tambah_bulan(y, m, 1)
            return 0.0
        finally:
            cursor.close()
            conn.close()

    #Catat setoran atau penarikan simpanan dengan perhitungan saldo atomik.
    def insert_transaksi(self, id_anggota, id_petugas, jenis, kategori, nominal, keterangan="", tanggal=None, denda=0.0):
        ParameterSimpanan.ensure_schema()
        nom = float(nominal or 0)
        dnd = float(denda or 0)
        if nom <= 0:
            raise ValueError("Nominal transaksi tidak boleh 0 rupiah.")
        if dnd < 0:
            raise ValueError("Nominal denda tidak boleh negatif.")

        jns = jenis.strip().lower()
        kat = kategori.strip().lower()
        if jns not in ("setoran", "penarikan"):
            raise ValueError("Jenis transaksi tidak valid.")
        if not kat:
            raise ValueError("Kategori simpanan tidak valid.")

        if jns == "penarikan":
            dnd = 0.0
            if nom < 50000:
                raise ValueError("Nominal penarikan minimal Rp 50.000.")
        elif nom <= dnd:
            raise ValueError("Nominal total setoran harus lebih besar dari nominal denda.")

        tgl = tanggal or date.today().isoformat()

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT saldo_total FROM v_saldo_anggota WHERE id_anggota = %s LIMIT 1",
                (int(id_anggota),),
            )
            saldo_row = cursor.fetchone()
            if not saldo_row:
                raise ValueError("Data anggota tidak ditemukan.")

            cursor.execute(
                "SELECT COALESCE(SUM(IF(jenis = 'setoran', nominal - COALESCE(denda, 0), -nominal)), 0) AS saldo_kat "
                "FROM transaksi_simpanan WHERE id_anggota = %s AND kategori = %s",
                (int(id_anggota), kat),
            )
            kat_row = cursor.fetchone()

            saldo_sebelum = float(saldo_row["saldo_total"] or 0)
            saldo_kat = float((kat_row or {}).get("saldo_kat", 0) or 0)

            if jns == "penarikan":
                if saldo_sebelum < nom:
                    raise ValueError("Total saldo simpanan anggota tidak mencukupi untuk penarikan ini.")
                if saldo_kat < nom:
                    raise ValueError(
                        f"Saldo simpanan {kat} tidak mencukupi (tersedia Rp {int(saldo_kat):,}).".replace(",", ".")
                    )
                saldo_sesudah = saldo_sebelum - nom
            else:
                cursor.execute(
                    "SELECT tipe_nominal, nominal_minimal FROM parameter_simpanan "
                    "WHERE LOWER(kode_kategori) = %s LIMIT 1",
                    (kat,),
                )
                param_row = cursor.fetchone()
                tipe_nom = str((param_row or {}).get("tipe_nominal") or "bebas").strip().lower()
                nom_min_param = float((param_row or {}).get("nominal_minimal") or 0)
                if kat != "pokok" and tipe_nom != "tetap" and nom_min_param <= 0 and (nom - dnd) < 50000:
                    raise ValueError("Nominal setoran minimal Rp 50.000.")
                saldo_sesudah = saldo_sebelum + (nom - dnd)

            cursor.execute(
                "INSERT INTO transaksi_simpanan "
                "(id_anggota, id_petugas, tanggal, jenis, kategori, nominal, denda, saldo_sebelum, saldo_sesudah, keterangan) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    int(id_anggota),
                    int(id_petugas),
                    tgl,
                    jns,
                    kat,
                    nom,
                    dnd,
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

    #Susun jadwal pembayaran simpanan wajib bulanan berdasarkan tgl_bergabung & riwayat setoran wajib.
    def get_jadwal_simpanan_wajib(self, id_anggota, status_filter="Semua Status", limit=None):
        ParameterSimpanan.ensure_schema()
        param_wajib = ParameterSimpanan().get_by_kode("wajib") or {}
        punya_tempo = bool(param_wajib.get("punya_tempo", 1))
        tarif_denda = float(param_wajib.get("nominal_denda") or 0) if punya_tempo else 0.0

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT tgl_bergabung FROM anggota WHERE id_anggota = %s LIMIT 1",
                (int(id_anggota),),
            )
            agt = cursor.fetchone()
            if not agt or not agt.get("tgl_bergabung"):
                return []

            tgl_gabung = _to_date_obj(agt["tgl_bergabung"])
            hari_ini = date.today()

            cursor.execute(
                "SELECT kode_transaksi, tanggal, nominal, COALESCE(denda, 0) AS denda, keterangan "
                "FROM transaksi_simpanan "
                "WHERE id_anggota = %s AND jenis = 'setoran' AND kategori = 'wajib' "
                "ORDER BY tanggal ASC, id_transaksi ASC",
                (int(id_anggota),),
            )
            bayar_map = {}
            for r in cursor.fetchall():
                tgl_trx = _to_date_obj(r["tanggal"])
                ym = (tgl_trx.year, tgl_trx.month)
                if ym not in bayar_map:
                    bayar_map[ym] = r

            end_y, end_m = _tambah_bulan(hari_ini.year, hari_ini.month, 2)
            if bayar_map:
                max_y, max_m = max(bayar_map.keys())
                if (max_y, max_m) > (end_y, end_m):
                    end_y, end_m = max_y, max_m

            bulan_nama = [
                "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
                "Juli", "Agustus", "September", "Oktober", "November", "Desember",
            ]

            hasil = []
            y, m = tgl_gabung.year, tgl_gabung.month
            ke = 1
            while (y, m) <= (end_y, end_m):
                jatuh_tempo = _akhir_bulan(y, m)
                trx = bayar_map.get((y, m))
                if trx:
                    status = "Lunas"
                    tgl_bayar = trx["tanggal"]
                    kode_trx = trx["kode_transaksi"]
                    nominal = float(trx["nominal"] or 0)
                    denda = float(trx["denda"] or 0)
                    ket = trx.get("keterangan") or f"Simpanan wajib {bulan_nama[m]} {y}"
                else:
                    tgl_bayar = None
                    kode_trx = "-"
                    nominal = 0.0
                    if punya_tempo and hari_ini > jatuh_tempo:
                        status = "Terlambat"
                        denda = tarif_denda
                    else:
                        status = "Belum Lunas"
                        denda = 0.0
                    ket = f"Periode {bulan_nama[m]} {y}"

                hasil.append({
                    "periode_ke": ke,
                    "periode_label": f"{bulan_nama[m]} {y}",
                    "tgl_jatuh_tempo": jatuh_tempo,
                    "tgl_bayar": tgl_bayar,
                    "kode_transaksi": kode_trx,
                    "nominal": nominal,
                    "denda": denda,
                    "status": status,
                    "keterangan": ket,
                })
                y, m = _tambah_bulan(y, m, 1)
                ke += 1

            st_f = str(status_filter or "").strip().lower()
            if st_f in ("belum lunas", "terlambat", "lunas"):
                hasil = [h for h in hasil if h["status"].lower() == st_f]

            if limit:
                belum = [h for h in hasil if h["status"] != "Lunas"]
                lunas = [h for h in hasil if h["status"] == "Lunas"]
                prioritas = belum + list(reversed(lunas))
                return prioritas[: int(limit)]

            return hasil
        finally:
            cursor.close()
            conn.close()

    #Ambil rincian saldo untuk setiap kategori simpanan yang terdaftar pada parameter_simpanan.
    def get_rincian_saldo_semua_kategori(self, id_anggota):
        ParameterSimpanan.ensure_schema()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT kategori, "
                "COALESCE(SUM(IF(jenis = 'setoran', nominal - COALESCE(denda, 0), -nominal)), 0) AS saldo "
                "FROM transaksi_simpanan WHERE id_anggota = %s GROUP BY kategori",
                (int(id_anggota),),
            )
            saldo_map = {str(r["kategori"]).lower(): float(r["saldo"] or 0) for r in cursor.fetchall()}

            params = ParameterSimpanan().get_semua()
            rincian = []
            seen = set()
            for p in params:
                kode = str(p["kode_kategori"]).lower()
                seen.add(kode)
                val = saldo_map.get(kode, 0.0)
                if p["status"] == "aktif" or abs(val) > 0:
                    rincian.append({
                        "kode_kategori": kode,
                        "nama_parameter": p["nama_parameter"],
                        "status": p["status"],
                        "saldo": val,
                    })

            for kode, val in saldo_map.items():
                if kode not in seen and abs(val) > 0:
                    rincian.append({
                        "kode_kategori": kode,
                        "nama_parameter": f"Simpanan {kode.capitalize()}",
                        "status": "aktif",
                        "saldo": val,
                    })

            total = sum(item["saldo"] for item in rincian)
            return {"rincian": rincian, "total": total}
        finally:
            cursor.close()
            conn.close()
