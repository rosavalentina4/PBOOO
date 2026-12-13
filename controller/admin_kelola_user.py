import os

from PyQt5 import QtGui, QtWidgets

from controller.ui_helper import terapkan_warna_status


#Controller menu Kelola User pada halaman Admin.
class AdminKelolaUserMixin:

    # Inisialisasi event filter, tabel, dan tombol CRUD pada menu Kelola User
    #Hubungkan seluruh kontrol pencarian, filter, tabel, dan form Kelola User.
    def _init_admin_kelola_user(self):
        self.btnRefreshUser.clicked.connect(self.muat_ulang_user)
        self.txtCariUser.textChanged.connect(lambda _t: self.muat_tabel_user())
        self.txtCariUser.returnPressed.connect(self.muat_tabel_user)
        self.cmbFilterRoleUser.currentIndexChanged.connect(lambda _i: self.muat_tabel_user())
        self.tblUser.itemSelectionChanged.connect(self.pilih_user)
        self.btnTambahUser.clicked.connect(self.tambah_user)
        self.btnEditUser.clicked.connect(self.ubah_user)
        self.btnHapusUser.clicked.connect(self.hapus_user)
        self.btnResetUser.clicked.connect(self.reset_form_user)

        img_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images"))
        self._icon_eye_open = QtGui.QIcon(os.path.join(img_dir, "icon_eye_open.png"))
        self._icon_eye_closed = QtGui.QIcon(os.path.join(img_dir, "icon_eye_closed.png"))
        self._act_toggle_pw_user = self.txtUserPassword.addAction(
            self._icon_eye_closed, QtWidgets.QLineEdit.TrailingPosition
        )
        self._act_toggle_pw_user.setCheckable(True)
        self._act_toggle_pw_user.setToolTip("Tampilkan / sembunyikan password")
        self._act_toggle_pw_user.toggled.connect(self._toggle_password_user)
        self._atur_mode_status_user(tambah_baru=True)

    # Kunci dropdown status ke Aktif saat tambah baru, dan buka pilihan saat ubah user
    def _atur_mode_status_user(self, tambah_baru=True):
        if tambah_baru:
            self.cmbUserStatus.setCurrentText("Aktif")
            self.cmbUserStatus.setEnabled(False)
        else:
            self.cmbUserStatus.setEnabled(True)

    # Menampilkan atau menyembunyikan teks password pada input password user Admin
    #Ubah echo mode input password user dan ikon mata sesuai status toggle.
    def _toggle_password_user(self, checked):
        if checked:
            self.txtUserPassword.setEchoMode(QtWidgets.QLineEdit.Normal)
            self._act_toggle_pw_user.setIcon(self._icon_eye_open)
        else:
            self.txtUserPassword.setEchoMode(QtWidgets.QLineEdit.Password)
            self._act_toggle_pw_user.setIcon(self._icon_eye_closed)

    # Mengembalikan filter Kelola User ke setelan default dan memuat ulang tabel
    #Reset kolom pencarian dan filter role ke nilai awal lalu muat ulang tabel user.
    def muat_ulang_user(self):
        self.txtCariUser.blockSignals(True)
        self.cmbFilterRoleUser.blockSignals(True)
        self.txtCariUser.clear()
        self.cmbFilterRoleUser.setCurrentIndex(0)
        self.txtCariUser.blockSignals(False)
        self.cmbFilterRoleUser.blockSignals(False)
        self.muat_tabel_user()

    # Memuat daftar akun admin dan petugas ke tabel Kelola User
    #Ambil data user sesuai kata kunci & role lalu tampilkan pada tabel.
    def muat_tabel_user(self):
        try:
            keyword = self.txtCariUser.text()
            role = self.cmbFilterRoleUser.currentText()
            rows = self.user_model.select_data_tabel(keyword, role)
            self.tblUser.setRowCount(0)
            for r in rows:
                row = self.tblUser.rowCount()
                self.tblUser.insertRow(row)
                vals = [
                    str(r[0]),
                    str(r[1]),
                    str(r[2]),
                    str(r[3]).capitalize(),
                    str(r[4]).capitalize(),
                ]
                for col, val in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(val)
                    if col == 4:
                        terapkan_warna_status(item, val)
                    self.tblUser.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat data user:\n{exc}")

    # Mengisi form input berdasarkan baris user yang dipilih pada tabel
    #Tampilkan detail user terpilih ke form edit di sebelah kanan.
    def pilih_user(self):
        row = self.tblUser.currentRow()
        if row < 0 or not self.tblUser.selectionModel().hasSelection():
            return
        self.txtUserId.setText(self.tblUser.item(row, 0).text())
        self.txtUserNama.setText(self.tblUser.item(row, 1).text())
        self.txtUserUsername.setText(self.tblUser.item(row, 2).text())
        self.txtUserPassword.clear()
        self.txtUserPassword.setPlaceholderText("Kosongkan jika tidak diubah")
        self._act_toggle_pw_user.setChecked(False)
        self.cmbUserRole.setCurrentText(self.tblUser.item(row, 3).text())
        self.cmbUserStatus.setCurrentText(self.tblUser.item(row, 4).text())
        self._atur_mode_status_user(tambah_baru=False)

    # Mengosongkan form input user dan menghapus pilihan baris tabel
    #Bersihkan seluruh isian form user agar siap untuk input baru.
    def reset_form_user(self):
        self.txtUserId.clear()
        self.txtUserNama.clear()
        self.txtUserUsername.clear()
        self.txtUserPassword.clear()
        self.txtUserPassword.setPlaceholderText("Password akun")
        self._act_toggle_pw_user.setChecked(False)
        self.cmbUserRole.setCurrentIndex(0)
        self.cmbUserStatus.setCurrentIndex(0)
        self._atur_mode_status_user(tambah_baru=True)
        self.tblUser.blockSignals(True)
        self.tblUser.clearSelection()
        self.tblUser.setCurrentCell(-1, -1)
        self.tblUser.blockSignals(False)

    # Menambahkan akun admin atau petugas baru ke database
    #Validasi input form dan simpan data user baru.
    def tambah_user(self):
        nama = self.txtUserNama.text().strip()
        username = self.txtUserUsername.text().strip()
        password = self.txtUserPassword.text()
        role = self.cmbUserRole.currentText()
        status = self.cmbUserStatus.currentText()

        if not nama or not username or not password:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nama, username, dan password wajib diisi!")
            return

        try:
            self.user_model.insert_data(nama, username, password, role, status)
            QtWidgets.QMessageBox.information(self, "Berhasil", "User berhasil ditambahkan.")
            self.reset_form_user()
            self.muat_tabel_user()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    # Memperbarui data akun user yang sedang dipilih
    #Validasi input dan perbarui data user terpilih di database.
    def ubah_user(self):
        id_user = self.txtUserId.text().strip()
        if not id_user:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih user pada tabel terlebih dahulu!")
            return

        nama = self.txtUserNama.text().strip()
        username = self.txtUserUsername.text().strip()
        password = self.txtUserPassword.text()
        role = self.cmbUserRole.currentText()
        status = self.cmbUserStatus.currentText()

        if not nama or not username:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nama lengkap dan username tidak boleh kosong!")
            return

        try:
            self.user_model.update_data(id_user, nama, username, password, role, status)
            QtWidgets.QMessageBox.information(self, "Berhasil", "Data user berhasil diperbarui.")
            self.reset_form_user()
            self.muat_tabel_user()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    # Menghapus akun user yang dipilih setelah konfirmasi
    #Hapus user terpilih jika bukan akun yang sedang login.
    def hapus_user(self):
        id_user = self.txtUserId.text().strip()
        if not id_user:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih user pada tabel terlebih dahulu!")
            return
        if int(id_user) == int(self.user_data["id_user"]):
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Tidak dapat menghapus akun yang sedang login!")
            return

        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            "Yakin akan menghapus user ini?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.user_model.delete_data(id_user)
                QtWidgets.QMessageBox.information(self, "Berhasil", "User berhasil dihapus.")
                self.reset_form_user()
                self.muat_tabel_user()
            except Exception as exc:
                QtWidgets.QMessageBox.warning(
                    self,
                    "Gagal",
                    f"User tidak dapat dihapus karena masih terkait dengan data transaksi:\n{exc}",
                )
