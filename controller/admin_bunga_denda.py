from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import terapkan_warna_status


#Controller menu Bunga & Denda pada halaman Admin.
class AdminBungaDendaMixin:

    # Inisialisasi event pencarian, tabel, dan tombol CRUD Parameter Bunga & Denda
    #Hubungkan seluruh kontrol pencarian, tabel, dan form Parameter Pinjaman.
    def _init_admin_bunga_denda(self):
        self.btnRefreshParam.clicked.connect(self.muat_ulang_parameter)
        self.txtCariParam.textChanged.connect(lambda _t: self.muat_tabel_parameter())
        self.txtCariParam.returnPressed.connect(self.muat_tabel_parameter)
        self.tblParameter.itemSelectionChanged.connect(self.pilih_parameter)
        self.btnTambahParam.clicked.connect(self.tambah_parameter)
        self.btnUbahParam.clicked.connect(self.ubah_parameter)
        self.btnHapusParam.clicked.connect(self.hapus_parameter)
        self.btnResetParam.clicked.connect(self.reset_form_parameter)

    # Mengembalikan pencarian parameter ke default dan memuat ulang tabel
    #Kosongkan kolom pencarian parameter lalu muat ulang daftar parameter.
    def muat_ulang_parameter(self):
        self.txtCariParam.blockSignals(True)
        self.txtCariParam.clear()
        self.txtCariParam.blockSignals(False)
        self.muat_tabel_parameter()

    # Memuat data parameter bunga dan denda ke dalam tabel
    #Ambil daftar parameter pinjaman sesuai kata kunci lalu tampilkan di tabel.
    def muat_tabel_parameter(self):
        try:
            rows = self.param_model.select_data_tabel(self.txtCariParam.text())
            self.tblParameter.setRowCount(0)
            for r in rows:
                row = self.tblParameter.rowCount()
                self.tblParameter.insertRow(row)
                vals = [
                    str(r[0]),
                    str(r[1]),
                    f"{float(r[2]):.2f}",
                    f"{float(r[3]):.2f}",
                    f"{int(r[4])} bln",
                    str(r[5]).capitalize(),
                ]
                for col, val in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(val)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, {
                            "id_parameter": r[0],
                            "nama_parameter": r[1],
                            "suku_bunga": float(r[2]),
                            "tarif_denda": float(r[3]),
                            "tenor_maks": int(r[4]),
                            "status": str(r[5]).capitalize(),
                            "keterangan": r[6] or "",
                        })
                    elif col in (2, 3, 4):
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    elif col == 5:
                        terapkan_warna_status(item, val)
                    self.tblParameter.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat parameter:\n{exc}")

    # Mengisi form parameter berdasarkan baris yang dipilih di tabel
    #Salin data parameter terpilih ke form input sebelah kanan.
    def pilih_parameter(self):
        row = self.tblParameter.currentRow()
        if row < 0:
            return
        data = self.tblParameter.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        self.txtParamId.setText(str(data["id_parameter"]))
        self.txtParamNama.setText(data["nama_parameter"])
        self.spnSukuBunga.setValue(data["suku_bunga"])
        self.spnTarifDenda.setValue(data["tarif_denda"])
        self.spnTenorMaks.setValue(data["tenor_maks"])
        self.cmbParamStatus.setCurrentText(data["status"])
        self.txtParamKeterangan.setPlainText(data["keterangan"])

    # Mengosongkan form parameter bunga & denda
    #Kembalikan isian form parameter ke nilai awal dan hapus pilihan tabel.
    def reset_form_parameter(self):
        self.txtParamId.clear()
        self.txtParamNama.clear()
        self.spnSukuBunga.setValue(0.0)
        self.spnTarifDenda.setValue(0.0)
        self.spnTenorMaks.setValue(12)
        self.cmbParamStatus.setCurrentIndex(0)
        self.txtParamKeterangan.clear()
        self.tblParameter.clearSelection()

    # Menambahkan parameter bunga & denda baru ke database
    #Validasi input dan simpan parameter pinjaman baru.
    def tambah_parameter(self):
        nama = self.txtParamNama.text().strip()
        if not nama:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nama parameter tidak boleh kosong!")
            return
        try:
            self.param_model.insert_data(
                nama,
                self.spnSukuBunga.value(),
                self.spnTarifDenda.value(),
                self.spnTenorMaks.value(),
                self.cmbParamStatus.currentText(),
                self.txtParamKeterangan.toPlainText(),
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Parameter pinjaman berhasil ditambahkan.")
            self.reset_form_parameter()
            self.muat_tabel_parameter()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    # Memperbarui parameter bunga & denda yang sedang dipilih
    #Validasi dan simpan perubahan parameter pinjaman terpilih.
    def ubah_parameter(self):
        id_param = self.txtParamId.text().strip()
        if not id_param:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih parameter pada tabel terlebih dahulu!")
            return
        nama = self.txtParamNama.text().strip()
        if not nama:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nama parameter tidak boleh kosong!")
            return
        try:
            self.param_model.update_data(
                id_param,
                nama,
                self.spnSukuBunga.value(),
                self.spnTarifDenda.value(),
                self.spnTenorMaks.value(),
                self.cmbParamStatus.currentText(),
                self.txtParamKeterangan.toPlainText(),
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Parameter pinjaman berhasil diperbarui.")
            self.reset_form_parameter()
            self.muat_tabel_parameter()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    # Menghapus parameter bunga & denda terpilih setelah konfirmasi
    #Hapus parameter terpilih jika tidak sedang direferensikan pengajuan.
    def hapus_parameter(self):
        id_param = self.txtParamId.text().strip()
        if not id_param:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih parameter pada tabel terlebih dahulu!")
            return

        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            "Yakin akan menghapus parameter ini?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.param_model.delete_data(id_param)
                QtWidgets.QMessageBox.information(self, "Berhasil", "Parameter berhasil dihapus.")
                self.reset_form_parameter()
                self.muat_tabel_parameter()
            except Exception as exc:
                QtWidgets.QMessageBox.warning(
                    self,
                    "Gagal",
                    f"Parameter tidak dapat dihapus karena masih dipakai oleh pengajuan pinjaman:\n{exc}",
                )
