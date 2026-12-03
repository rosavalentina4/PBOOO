from model.connectiondb import get_connection


class ParameterPinjaman:
    """Model untuk tabel parameter_pinjaman (Bunga & Denda)."""

    def select_data_tabel(self, keyword=""):
        """Ambil daftar parameter pinjaman untuk tabel admin."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            sql = (
                "SELECT id_parameter, nama_parameter, suku_bunga, tarif_denda, "
                "tenor_maks, status, keterangan "
                "FROM parameter_pinjaman"
            )
            params = []
            kw = str(keyword or "").strip()
            if kw:
                sql += " WHERE nama_parameter LIKE %s OR CAST(id_parameter AS CHAR) LIKE %s"
                like = f"%{kw}%"
                params.extend([like, like])
            sql += " ORDER BY id_parameter ASC"
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def get_aktif(self):
        """Ambil parameter pinjaman berstatus aktif untuk pilihan pengajuan & simulasi."""
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = (
                "SELECT id_parameter, nama_parameter, suku_bunga, tarif_denda, tenor_maks, keterangan "
                "FROM parameter_pinjaman WHERE status = 'aktif' ORDER BY id_parameter ASC"
            )
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def insert_data(self, nama_parameter, suku_bunga, tarif_denda, tenor_maks, status="aktif", keterangan=""):
        """Tambah parameter bunga & denda baru."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT id_parameter FROM parameter_pinjaman WHERE nama_parameter = %s",
                (nama_parameter.strip(),),
            )
            if cursor.fetchone():
                raise ValueError(f"Nama parameter '{nama_parameter}' sudah ada.")

            sql = (
                "INSERT INTO parameter_pinjaman "
                "(nama_parameter, suku_bunga, tarif_denda, tenor_maks, status, keterangan) "
                "VALUES (%s, %s, %s, %s, %s, %s)"
            )
            cursor.execute(
                sql,
                (
                    nama_parameter.strip(),
                    float(suku_bunga),
                    float(tarif_denda),
                    int(tenor_maks),
                    status.strip().lower(),
                    keterangan.strip() or None,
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

    def update_data(self, id_parameter, nama_parameter, suku_bunga, tarif_denda, tenor_maks, status, keterangan=""):
        """Ubah parameter bunga & denda berdasarkan id_parameter."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT id_parameter FROM parameter_pinjaman WHERE nama_parameter = %s AND id_parameter <> %s",
                (nama_parameter.strip(), int(id_parameter)),
            )
            if cursor.fetchone():
                raise ValueError(f"Nama parameter '{nama_parameter}' sudah digunakan.")

            sql = (
                "UPDATE parameter_pinjaman SET nama_parameter = %s, suku_bunga = %s, "
                "tarif_denda = %s, tenor_maks = %s, status = %s, keterangan = %s "
                "WHERE id_parameter = %s"
            )
            cursor.execute(
                sql,
                (
                    nama_parameter.strip(),
                    float(suku_bunga),
                    float(tarif_denda),
                    int(tenor_maks),
                    status.strip().lower(),
                    keterangan.strip() or None,
                    int(id_parameter),
                ),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def delete_data(self, id_parameter):
        """Hapus parameter pinjaman berdasarkan id_parameter."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM parameter_pinjaman WHERE id_parameter = %s", (int(id_parameter),))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
