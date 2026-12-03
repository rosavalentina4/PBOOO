from model.connectiondb import get_connection, hash_password


class User:
    """Model untuk tabel users (Admin, Petugas, dan akun Anggota)."""

    def login(self, username, password):
        """Autentikasi username dan password; kembalikan dict user atau None."""
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            pwd_hash = hash_password(password)
            sql = (
                "SELECT id_user, nama_lengkap, username, role, status "
                "FROM users "
                "WHERE username = %s AND (password = %s OR password = %s) "
                "LIMIT 1"
            )
            cursor.execute(sql, (username.strip(), pwd_hash, password))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    def select_data_tabel(self, keyword="", role="Semua Role"):
        """Ambil daftar akun admin & petugas untuk halaman Kelola User."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            sql = (
                "SELECT id_user, nama_lengkap, username, role, status "
                "FROM users WHERE role IN ('admin', 'petugas')"
            )
            params = []

            role_lower = str(role or "").strip().lower()
            if role_lower in ("admin", "petugas"):
                sql += " AND role = %s"
                params.append(role_lower)

            kw = str(keyword or "").strip()
            if kw:
                sql += " AND (nama_lengkap LIKE %s OR username LIKE %s OR CAST(id_user AS CHAR) LIKE %s)"
                like = f"%{kw}%"
                params.extend([like, like, like])

            sql += " ORDER BY id_user ASC"
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def insert_data(self, nama_lengkap, username, password, role, status="aktif"):
        """Tambah akun admin/petugas baru."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT id_user FROM users WHERE username = %s", (username.strip(),))
            if cursor.fetchone():
                raise ValueError(f"Username '{username}' sudah digunakan.")

            sql = (
                "INSERT INTO users (nama_lengkap, username, password, role, status) "
                "VALUES (%s, %s, %s, %s, %s)"
            )
            cursor.execute(
                sql,
                (
                    nama_lengkap.strip(),
                    username.strip(),
                    hash_password(password),
                    role.strip().lower(),
                    status.strip().lower(),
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

    def update_data(self, id_user, nama_lengkap, username, password, role, status):
        """Ubah data user; password hanya diganti jika diisi."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT id_user FROM users WHERE username = %s AND id_user <> %s",
                (username.strip(), int(id_user)),
            )
            if cursor.fetchone():
                raise ValueError(f"Username '{username}' sudah digunakan user lain.")

            if str(password or "").strip():
                sql = (
                    "UPDATE users SET nama_lengkap = %s, username = %s, password = %s, "
                    "role = %s, status = %s WHERE id_user = %s"
                )
                params = (
                    nama_lengkap.strip(),
                    username.strip(),
                    hash_password(password),
                    role.strip().lower(),
                    status.strip().lower(),
                    int(id_user),
                )
            else:
                sql = (
                    "UPDATE users SET nama_lengkap = %s, username = %s, "
                    "role = %s, status = %s WHERE id_user = %s"
                )
                params = (
                    nama_lengkap.strip(),
                    username.strip(),
                    role.strip().lower(),
                    status.strip().lower(),
                    int(id_user),
                )
            cursor.execute(sql, params)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def delete_data(self, id_user):
        """Hapus akun user berdasarkan id_user."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM users WHERE id_user = %s", (int(id_user),))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def ubah_password(self, id_user, password_lama, password_baru):
        """Verifikasi password lama dan simpan password baru."""
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT password FROM users WHERE id_user = %s LIMIT 1",
                (int(id_user),),
            )
            row = cursor.fetchone()
            if not row:
                raise ValueError("Akun user tidak ditemukan.")

            hash_lama = hash_password(password_lama)
            if row["password"] not in (hash_lama, password_lama):
                raise ValueError("Password lama tidak sesuai.")

            cursor.execute(
                "UPDATE users SET password = %s WHERE id_user = %s",
                (hash_password(password_baru), int(id_user)),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
