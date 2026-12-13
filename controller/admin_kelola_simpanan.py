from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import terapkan_warna_status
from model.connectiondb import format_rupiah


#Controller menu Kelola Simpanan pada halaman Admin.
class AdminKelolaSimpananMixin:

    #Sambungkan tombol dan siapkan form simpanan.
    def _init_admin_kelola_simpanan(self):
        self.btnRefreshParamSimpanan.clicked.connect(self.muat_ulang_param_simpanan)
        self.txtCariParamSimpanan.textChanged.connect(lambda _t: self.muat_tabel_param_simpanan())
        self.txtCariParamSimpanan.returnPressed.connect(self.muat_tabel_param_simpanan)
        self.tblParamSimpanan.itemSelectionChanged.connect(self.pilih_param_simpanan)
        self.btnTambahParamSimp.clicked.connect(self.tambah_param_simpanan)
        self.btnUbahParamSimp.clicked.connect(self.ubah_param_simpanan)
        self.btnHapusParamSimp.clicked.connect(self.hapus_param_simpanan)
        self.btnResetParamSimp.clicked.connect(self.reset_form_param_simpanan)
        self.cmbParamSimpTempo.currentIndexChanged.connect(self._on_tempo_simpanan_berubah)
        self.reset_form_param_simpanan()

    #Atur denda saat pilihan tempo berubah.
    def _on_tempo_simpanan_berubah(self):
        punya_tempo = self.cmbParamSimpTempo.currentIndex() == 1
        self.spnParamSimpDenda.setEnabled(True)
        if not punya_tempo and not self.txtParamSimpId.text().strip():
            self.spnParamSimpDenda.setValue(0)

    #Kosongkan pencarian lalu muat ulang tabel.
    def muat_ulang_param_simpanan(self):
        self.txtCariParamSimpanan.blockSignals(True)
        self.txtCariParamSimpanan.clear()
        self.txtCariParamSimpanan.blockSignals(False)
        self.muat_tabel_param_simpanan()

    #Tampilkan daftar simpanan sesuai pencarian.
    def muat_tabel_param_simpanan(self):
        try:
            rows = self.param_simpanan_model.select_data_tabel(self.txtCariParamSimpanan.text())
            self.tblParamSimpanan.setRowCount(0)
            for r in rows:
                row = self.tblParamSimpanan.rowCount()
                self.tblParamSimpanan.insertRow(row)
                tipe_txt = "Tetap" if str(r.get("tipe_nominal") or "bebas").lower() == "tetap" else "Bebas"
                tempo_txt = "Bulanan (Akhir Bulan)" if r["punya_tempo"] else "Tidak Ada Tempo"
                status_txt = str(r["status"]).capitalize()
                vals = [
                    str(r["id_parameter"]),
                    str(r["nama_parameter"]),
                    tipe_txt,
                    format_rupiah(r.get("nominal_minimal") or 0),
                    tempo_txt,
                    format_rupiah(r["nominal_denda"]),
                    status_txt,
                    str(r["keterangan"] or "-"),
                ]
                for col, val in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(val)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, r)
                    elif col in (3, 5):
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col == 6:
                        terapkan_warna_status(item, val)
                    self.tblParamSimpanan.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat parameter simpanan:\n{exc}")

    #Isi form dari baris yang dipilih.
    def pilih_param_simpanan(self):
        row = self.tblParamSimpanan.currentRow()
        if row < 0 or not self.tblParamSimpanan.selectionModel().hasSelection():
            return
        data = self.tblParamSimpanan.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        self.txtParamSimpId.setText(str(data["id_parameter"]))
        self.txtParamSimpNama.setText(str(data["nama_parameter"]))
        tipe = str(data.get("tipe_nominal") or "bebas").strip().lower()
        self.cmbParamSimpTipeNominal.setCurrentText("Tetap" if tipe == "tetap" else "Bebas")
        self.spnParamSimpNominalMin.setValue(float(data.get("nominal_minimal") or 0))
        self.cmbParamSimpTempo.setCurrentIndex(1 if data["punya_tempo"] else 0)
        self.spnParamSimpDenda.setValue(float(data["nominal_denda"] or 0))
        st = str(data["status"]).strip().lower()
        self.cmbParamSimpStatus.setCurrentText("Aktif" if st == "aktif" else "Nonaktif")
        self.cmbParamSimpStatus.setEnabled(True)
        self.txtParamSimpKeterangan.setPlainText(str(data.get("keterangan") or ""))

        try:
            bisa_hapus, alasan = self.param_simpanan_model.cek_bisa_hapus(data["id_parameter"])
        except Exception:
            bisa_hapus, alasan = False, "Gagal memeriksa keterkaitan transaksi parameter simpanan."
        self.btnHapusParamSimp.setEnabled(bisa_hapus)
        self.btnHapusParamSimp.setToolTip("" if bisa_hapus else alasan)

    #Kembalikan form ke kondisi awal.
    def reset_form_param_simpanan(self):
        self.txtParamSimpId.clear()
        self.txtParamSimpNama.clear()
        self.cmbParamSimpTipeNominal.setCurrentIndex(0)
        self.spnParamSimpNominalMin.setValue(0)
        self.cmbParamSimpTempo.setCurrentIndex(0)
        self.spnParamSimpDenda.setValue(0)
        self.cmbParamSimpStatus.setCurrentText("Aktif")
        self.cmbParamSimpStatus.setEnabled(False)
        self.txtParamSimpKeterangan.clear()
        self.btnHapusParamSimp.setEnabled(False)
        self.btnHapusParamSimp.setToolTip("Pilih parameter simpanan pada tabel terlebih dahulu.")
        self.tblParamSimpanan.blockSignals(True)
        self.tblParamSimpanan.clearSelection()
        self.tblParamSimpanan.setCurrentCell(-1, -1)
        self.tblParamSimpanan.blockSignals(False)

    #Simpan jenis simpanan baru dari form.
    def tambah_param_simpanan(self):
        nama = self.txtParamSimpNama.text().strip()
        if not nama:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nama simpanan tidak boleh kosong!")
            return
        try:
            self.param_simpanan_model.insert_data(
                nama,
                self.cmbParamSimpTempo.currentIndex() == 1,
                self.spnParamSimpDenda.value(),
                "aktif",
                self.txtParamSimpKeterangan.toPlainText(),
                tipe_nominal=self.cmbParamSimpTipeNominal.currentText().strip().lower(),
                nominal_minimal=self.spnParamSimpNominalMin.value(),
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Parameter simpanan berhasil ditambahkan.")
            self.reset_form_param_simpanan()
            self.muat_tabel_param_simpanan()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    #Hapus simpanan setelah mengecek keterkaitannya
    def hapus_param_simpanan(self):
        id_param = self.txtParamSimpId.text().strip()
        if not id_param:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih parameter simpanan pada tabel terlebih dahulu!")
            return
        try:
            bisa_hapus, alasan = self.param_simpanan_model.cek_bisa_hapus(id_param)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memeriksa keterkaitan transaksi:\n{exc}")
            return
        if not bisa_hapus:
            self.btnHapusParamSimp.setEnabled(False)
            self.btnHapusParamSimp.setToolTip(alasan)
            QtWidgets.QMessageBox.warning(self, "Tidak Dapat Dihapus", alasan)
            return

        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            "Yakin akan menghapus parameter simpanan ini?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.param_simpanan_model.delete_data(id_param)
                QtWidgets.QMessageBox.information(self, "Berhasil", "Parameter simpanan berhasil dihapus.")
                self.reset_form_param_simpanan()
                self.muat_tabel_param_simpanan()
            except Exception as exc:
                QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    #Simpan perubahan pada simpanan yang dipilih.
    def ubah_param_simpanan(self):
        id_param = self.txtParamSimpId.text().strip()
        if not id_param:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih parameter simpanan pada tabel terlebih dahulu!")
            return
        nama = self.txtParamSimpNama.text().strip()
        if not nama:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nama simpanan tidak boleh kosong!")
            return
        try:
            self.param_simpanan_model.update_data(
                id_param,
                nama,
                self.cmbParamSimpTempo.currentIndex() == 1,
                self.spnParamSimpDenda.value(),
                self.cmbParamSimpStatus.currentText(),
                self.txtParamSimpKeterangan.toPlainText(),
                tipe_nominal=self.cmbParamSimpTipeNominal.currentText().strip().lower(),
                nominal_minimal=self.spnParamSimpNominalMin.value(),
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Parameter simpanan berhasil diperbarui.")
            self.reset_form_param_simpanan()
            self.muat_tabel_param_simpanan()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    #Hapus simpanan setelah mengecek keterkaitannya.
    def hapus_param_simpanan(self):
        id_param = self.txtParamSimpId.text().strip()
        if not id_param:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih parameter simpanan pada tabel terlebih dahulu!")
            return
        try:
            bisa_hapus, alasan = self.param_simpanan_model.cek_bisa_hapus(id_param)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memeriksa keterkaitan transaksi:\n{exc}")
            return
        if not bisa_hapus:
            self.btnHapusParamSimp.setEnabled(False)
            self.btnHapusParamSimp.setToolTip(alasan)
            QtWidgets.QMessageBox.warning(self, "Tidak Dapat Dihapus", alasan)
            return

        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            "Yakin akan menghapus parameter simpanan ini?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.param_simpanan_model.delete_data(id_param)
                QtWidgets.QMessageBox.information(self, "Berhasil", "Parameter simpanan berhasil dihapus.")
                self.reset_form_param_simpanan()
                self.muat_tabel_param_simpanan()
            except Exception as exc:
                QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))
