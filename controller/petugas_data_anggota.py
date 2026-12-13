import os

from PyQt5 import QtCore, QtGui, QtWidgets

from controller.ui_helper import terapkan_warna_status
from model.connectiondb import format_rupiah


#Controller menu Kelola Data Anggota pada halaman Petugas.
class PetugasDataAnggotaMixin:

    # Inisialisasi event pencarian, filter, tabel, dan tombol CRUD Data Anggota
    #Hubungkan kontrol pencarian langsung, filter status, tabel, dan form anggota.
    def _init_petugas_data_anggota(self):
        self.btnRefreshAnggota.clicked.connect(self.muat_ulang_anggota)
        self.txtCariAnggota.textChanged.connect(lambda _t: self.muat_tabel_anggota())
        self.txtCariAnggota.returnPressed.connect(self.muat_tabel_anggota)
        self.cmbFilterStatusAnggota.currentIndexChanged.connect(lambda _i: self.muat_tabel_anggota())
        self.tblAnggota.itemSelectionChanged.connect(self.pilih_anggota)
        self.btnTambahAnggota.clicked.connect(self.tambah_anggota)
        self.btnEditAnggota.clicked.connect(self.ubah_anggota)
        self.btnHapusAnggota.clicked.connect(self.hapus_anggota)
        self.btnResetAnggota.clicked.connect(self.reset_form_anggota)

        img_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images"))
        self._icon_eye_open = QtGui.QIcon(os.path.join(img_dir, "icon_eye_open.png"))
        self._icon_eye_closed = QtGui.QIcon(os.path.join(img_dir, "icon_eye_closed.png"))
        self._act_toggle_pw = self.txtAnggotaPassword.addAction(
            self._icon_eye_closed, QtWidgets.QLineEdit.TrailingPosition
        )
        self._act_toggle_pw.setCheckable(True)
        self._act_toggle_pw.setToolTip("Tampilkan / sembunyikan password")
        self._act_toggle_pw.toggled.connect(self._toggle_password_anggota)

        self._atur_mode_status_anggota(tambah_baru=True)
        self.spnSimpananPokok.setReadOnly(True)
        self.spnSimpananPokok.setButtonSymbols(QtWidgets.QAbstractSpinBox.NoButtons)
        self.spnSimpananPokok.setValue(50000)

    # Menampilkan atau menyembunyikan teks password pada input password anggota
    #Ubah echo mode input password dan ikon mata sesuai status toggle.
    def _toggle_password_anggota(self, checked):
        if checked:
            self.txtAnggotaPassword.setEchoMode(QtWidgets.QLineEdit.Normal)
            self._act_toggle_pw.setIcon(self._icon_eye_open)
        else:
            self.txtAnggotaPassword.setEchoMode(QtWidgets.QLineEdit.Password)
            self._act_toggle_pw.setIcon(self._icon_eye_closed)

    # Mengunci dropdown status ke Aktif saat tambah baru, dan membuka pilihan saat ubah data anggota
    #Kunci status ke Aktif untuk pendaftaran anggota baru; izinkan edit untuk anggota terdaftar.
    def _atur_mode_status_anggota(self, tambah_baru=True):
        if tambah_baru:
            self.cmbAnggotaStatus.setCurrentText("Aktif")
            self.cmbAnggotaStatus.setEnabled(False)
        else:
            self.cmbAnggotaStatus.setEnabled(True)

    # Mengembalikan filter Data Anggota ke setelan default dan memuat ulang tabel
    #Reset pencarian & filter status anggota ke awal lalu muat ulang tabel anggota.
    def muat_ulang_anggota(self):
        self.txtCariAnggota.blockSignals(True)
        self.cmbFilterStatusAnggota.blockSignals(True)
        self.txtCariAnggota.clear()
        self.cmbFilterStatusAnggota.setCurrentIndex(0)
        self.txtCariAnggota.blockSignals(False)
        self.cmbFilterStatusAnggota.blockSignals(False)
        self.muat_tabel_anggota()

    # Memuat data seluruh anggota beserta akun dan saldo ke dalam tabel
    #Ambil daftar anggota sesuai kata kunci & status lalu tampilkan di tabel.
    def muat_tabel_anggota(self):
        try:
            keyword = self.txtCariAnggota.text()
            status = self.cmbFilterStatusAnggota.currentText()
            rows = self.anggota_model.select_data_tabel(keyword, status)

            self.tblAnggota.setRowCount(0)
            for r in rows:
                row = self.tblAnggota.rowCount()
                self.tblAnggota.insertRow(row)
                vals = [
                    str(r["kode_anggota"]),
                    str(r["nik"]),
                    str(r["nama_lengkap"]),
                    str(r["no_hp"]),
                    str(r["alamat"] or "-"),
                    str(r["username"]),
                    format_rupiah(r["saldo_pokok"]),
                    format_rupiah(r["saldo_total"]),
                    str(r["status"]).capitalize(),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, r)
                    elif col in (6, 7):
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col == 8:
                        terapkan_warna_status(item, text)
                    self.tblAnggota.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat data anggota:\n{exc}")

    # Mengisi form data & akun anggota berdasarkan baris terpilih pada tabel
    #Salin data anggota yang dipilih di tabel ke form input sebelah kanan.
    def pilih_anggota(self):
        row = self.tblAnggota.currentRow()
        if row < 0 or not self.tblAnggota.selectionModel().hasSelection():
            return
        data = self.tblAnggota.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        self.txtAnggotaId.setText(str(data["kode_anggota"]))
        self.txtAnggotaNik.setText(str(data["nik"]))
        self.txtAnggotaNama.setText(str(data["nama_lengkap"]))
        self.txtAnggotaHp.setText(str(data["no_hp"]))
        self.txtAnggotaAlamat.setPlainText(str(data["alamat"] or ""))
        self.txtAnggotaUsername.setText(str(data["username"]))
        self.txtAnggotaPassword.clear()
        self.txtAnggotaPassword.setPlaceholderText("Kosongkan jika tidak diubah")
        self._act_toggle_pw.setChecked(False)
        self.spnSimpananPokok.setValue(float(data.get("saldo_pokok") or 0))
        self.spnSimpananPokok.setReadOnly(True)
        self.spnSimpananPokok.setEnabled(False)
        self._atur_mode_status_anggota(tambah_baru=False)
        self.cmbAnggotaStatus.setCurrentText(str(data["status"]).capitalize())

    # Mengosongkan form input data anggota dan menghapus pilihan tabel
    #Reset seluruh isian form data & akun anggota ke kondisi input baru.
    def reset_form_anggota(self):
        self.txtAnggotaId.clear()
        self.txtAnggotaNik.clear()
        self.txtAnggotaNama.clear()
        self.txtAnggotaHp.clear()
        self.txtAnggotaAlamat.clear()
        self.txtAnggotaUsername.clear()
        self.txtAnggotaPassword.clear()
        self.txtAnggotaPassword.setPlaceholderText("Password awal akun")
        self._act_toggle_pw.setChecked(False)
        self.spnSimpananPokok.setValue(50000)
        self.spnSimpananPokok.setReadOnly(True)
        self.spnSimpananPokok.setEnabled(True)
        self._atur_mode_status_anggota(tambah_baru=True)
        self.spnSimpananPokok.setReadOnly(True)
        self.spnSimpananPokok.setButtonSymbols(QtWidgets.QAbstractSpinBox.NoButtons)
        self.spnSimpananPokok.setValue(50000)
        self.tblAnggota.blockSignals(True)
        self.tblAnggota.clearSelection()
        self.tblAnggota.setCurrentCell(-1, -1)
        self.tblAnggota.blockSignals(False)

    # Mengambil ID anggota numerik dari baris terpilih atau kode anggota pada form
    #Kembalikan id_anggota integer yang sedang aktif dipilih di tabel atau form.
    def _id_anggota_terpilih(self):
        row = self.tblAnggota.currentRow()
        if row >= 0:
            data = self.tblAnggota.item(row, 0).data(QtCore.Qt.UserRole)
            if data and data.get("kode_anggota") == self.txtAnggotaId.text().strip():
                return int(data["id_anggota"])
        kode = self.txtAnggotaId.text().strip()
        if kode:
            d = self.anggota_model.get_by_kode_or_id(kode)
            if d:
                return int(d["id_anggota"])
        return None

    # Menyimpan data anggota baru beserta akun login dan simpanan pokok awal
    #Validasi isian form (termasuk NIK 16 digit) lalu simpan anggota baru.
    def tambah_anggota(self):
        nik = self.txtAnggotaNik.text().strip()
        nama = self.txtAnggotaNama.text().strip()
        hp = self.txtAnggotaHp.text().strip()
        alamat = self.txtAnggotaAlamat.toPlainText().strip()
        username = self.txtAnggotaUsername.text().strip()
        password = self.txtAnggotaPassword.text()
        pokok = self.spnSimpananPokok.value()
        status = "Aktif"

        if not nik or not nama or not hp or not username or not password:
            QtWidgets.QMessageBox.warning(
                self, "Validasi", "NIK, Nama, No. HP, Username, dan Password wajib diisi!"
            )
            return
        if len(nik) != 16 or not nik.isdigit():
            QtWidgets.QMessageBox.warning(self, "Validasi", "NIK harus terdiri dari 16 digit angka!")
            return

        try:
            self.anggota_model.insert_data(
                nik, nama, hp, alamat, username, password, pokok, status, self.id_petugas
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Anggota baru berhasil ditambahkan.")
            self.reset_form_anggota()
            self.muat_tabel_anggota()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    # Memperbarui profil dan akun anggota yang dipilih
    #Validasi input dan simpan perubahan data anggota terpilih.
    def ubah_anggota(self):
        id_anggota = self._id_anggota_terpilih()
        if not id_anggota:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih anggota pada tabel terlebih dahulu!")
            return

        nik = self.txtAnggotaNik.text().strip()
        nama = self.txtAnggotaNama.text().strip()
        hp = self.txtAnggotaHp.text().strip()
        alamat = self.txtAnggotaAlamat.toPlainText().strip()
        username = self.txtAnggotaUsername.text().strip()
        password = self.txtAnggotaPassword.text()
        status = self.cmbAnggotaStatus.currentText()

        if not nik or not nama or not hp or not username:
            QtWidgets.QMessageBox.warning(
                self, "Validasi", "NIK, Nama, No. HP, dan Username tidak boleh kosong!"
            )
            return
        if len(nik) != 16 or not nik.isdigit():
            QtWidgets.QMessageBox.warning(self, "Validasi", "NIK harus terdiri dari 16 digit angka!")
            return

        try:
            self.anggota_model.update_data(id_anggota, nik, nama, hp, alamat, username, password, status)
            QtWidgets.QMessageBox.information(self, "Berhasil", "Data anggota berhasil diperbarui.")
            self.reset_form_anggota()
            self.muat_tabel_anggota()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    # Menghapus data & akun anggota terpilih setelah konfirmasi
    #Hapus anggota terpilih beserta riwayat terkait setelah konfirmasi petugas.
    def hapus_anggota(self):
        id_anggota = self._id_anggota_terpilih()
        if not id_anggota:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih anggota pada tabel terlebih dahulu!")
            return

        try:
            if self.anggota_model.masih_punya_angsuran(id_anggota):
                QtWidgets.QMessageBox.warning(
                    self,
                    "Tidak Dapat Dihapus",
                    "Anggota ini masih memiliki angsuran yang belum lunas sehingga tidak dapat dihapus.",
                )
                return
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memeriksa status angsuran anggota:\n{exc}")
            return

        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            "Yakin akan menghapus data & akun anggota ini?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.anggota_model.delete_data(id_anggota)
                if (
                    self.anggota_simpanan_terpilih
                    and int(self.anggota_simpanan_terpilih["id_anggota"]) == int(id_anggota)
                ):
                    self.reset_form_simpanan()
                QtWidgets.QMessageBox.information(self, "Berhasil", "Data anggota berhasil dihapus.")
                self.reset_form_anggota()
                self.muat_tabel_anggota()
            except Exception as exc:
                QtWidgets.QMessageBox.warning(
                    self,
                    "Gagal",
                    f"Gagal menghapus data anggota:\n{exc}",
                )
