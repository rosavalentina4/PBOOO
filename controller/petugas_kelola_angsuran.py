from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import terapkan_warna_status
from model.connectiondb import format_rupiah, format_tanggal


#Controller menu Kelola Angsuran pada halaman Petugas.
class PetugasKelolaAngsuranMixin:

    # Inisialisasi filter, perhitungan denda otomatis, dan tombol Kelola Angsuran
    #Hubungkan seluruh kontrol pencarian, denda otomatis, dan pembayaran angsuran.
    def _init_petugas_kelola_angsuran(self):
        self.dateBayarAngsuran.setDate(QtCore.QDate.currentDate())
        self.btnRefreshAngsuran.clicked.connect(self.muat_ulang_angsuran)
        self.txtCariAngsuran.textChanged.connect(lambda _t: self.muat_tabel_angsuran())
        self.txtCariAngsuran.returnPressed.connect(self.muat_tabel_angsuran)
        self.cmbFilterStatusAngsuran.currentIndexChanged.connect(lambda _i: self.muat_tabel_angsuran())
        self.tblAngsuran.itemSelectionChanged.connect(self.pilih_angsuran)
        self.dateBayarAngsuran.dateChanged.connect(lambda _d: self.hitung_otomatis_denda())
        self.spnHariTerlambat.valueChanged.connect(lambda _v: self._perbarui_denda_dari_hari())
        self.spnNominalPokokBunga.valueChanged.connect(lambda _v: self._perbarui_denda_dari_hari())
        self.spnNominalDenda.valueChanged.connect(lambda _v: self.perbarui_total_bayar())
        self.chkBayarDenda.toggled.connect(lambda _c: self.perbarui_total_bayar())
        self.btnCatatAngsuran.clicked.connect(self.catat_bayar_angsuran)
        self.btnUbahAngsuran.clicked.connect(self.ubah_angsuran)
        self.btnResetAngsuran.clicked.connect(self.reset_form_angsuran)

    # Mengembalikan filter Kelola Angsuran ke setelan default dan memuat ulang tabel
    #Reset pencarian & filter status angsuran ke default lalu muat ulang tabel.
    def muat_ulang_angsuran(self):
        self.txtCariAngsuran.blockSignals(True)
        self.cmbFilterStatusAngsuran.blockSignals(True)
        self.txtCariAngsuran.clear()
        self.cmbFilterStatusAngsuran.setCurrentIndex(0)
        self.txtCariAngsuran.blockSignals(False)
        self.cmbFilterStatusAngsuran.blockSignals(False)
        self.muat_tabel_angsuran()

    # Memuat data jadwal angsuran pinjaman ke tabel Kelola Angsuran
    #Ambil daftar angsuran sesuai status & kata kunci lalu tampilkan pada tabel.
    def muat_tabel_angsuran(self):
        try:
            keyword = self.txtCariAngsuran.text()
            status = self.cmbFilterStatusAngsuran.currentText()
            rows = self.angsuran_model.select_data_tabel(status, keyword)

            self.tblAngsuran.setRowCount(0)
            for r in rows:
                row = self.tblAngsuran.rowCount()
                self.tblAngsuran.insertRow(row)
                if r["total_bayar"] is not None:
                    total_tampil = float(r["total_bayar"])
                else:
                    total_tampil = float(r["nominal_pokok"]) + float(r["nominal_bunga"]) + float(r["nominal_denda"])

                vals = [
                    str(r["kode_angsuran"]),
                    str(r["kode_pinjaman"]),
                    str(r["nama_anggota"]),
                    str(r["angsuran_ke"]),
                    format_tanggal(r["tgl_jatuh_tempo"]),
                    format_rupiah(total_tampil),
                    str(r["status"]).replace("_", " ").title(),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, r)
                    elif col == 3:
                        item.setTextAlignment(QtCore.Qt.AlignCenter)
                    elif col == 5:
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col == 6:
                        terapkan_warna_status(item, text)
                    self.tblAngsuran.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat data angsuran:\n{exc}")

    # Mengisi form pembayaran angsuran dari baris terpilih dan menghitung denda
    #Tampilkan data angsuran terpilih ke form pembayaran dan hitung denda keterlambatan.
    def pilih_angsuran(self):
        row = self.tblAngsuran.currentRow()
        if row < 0:
            return
        data = self.tblAngsuran.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        self.angsuran_terpilih = data

        widgets = (
            self.dateBayarAngsuran,
            self.spnNominalPokokBunga,
            self.spnHariTerlambat,
            self.spnNominalDenda,
            self.chkBayarDenda,
        )
        for w in widgets:
            w.blockSignals(True)

        self.txtAngsuranId.setText(str(data["kode_angsuran"]))
        self.txtAngsuranIdPinjaman.setText(str(data["kode_pinjaman"]))
        self.txtAngsuranNamaAnggota.setText(str(data["nama_anggota"]))
        self.spnAngsuranKe.setValue(int(data["angsuran_ke"]))

        if data.get("tanggal_bayar"):
            self.dateBayarAngsuran.setDate(self._to_qdate(data["tanggal_bayar"]))
        else:
            self.dateBayarAngsuran.setDate(QtCore.QDate.currentDate())

        pokok_bunga = float(data["nominal_pokok"]) + float(data["nominal_bunga"])
        self.spnNominalPokokBunga.setValue(pokok_bunga)

        if data["status"] == "lunas":
            self.spnHariTerlambat.setValue(int(data["hari_terlambat"] or 0))
            self.spnNominalDenda.setValue(float(data["nominal_denda"] or 0))
            self.chkBayarDenda.setChecked(bool(data["denda_dibayar"]))

        for w in widgets:
            w.blockSignals(False)

        if data["status"] == "lunas":
            self.perbarui_total_bayar()
        else:
            self.hitung_otomatis_denda()

    # Menghitung ulang total bayar (pokok + bunga + denda jika dicentang)
    #Perbarui tampilan total bayar berdasarkan nominal angsuran dan status checkbox denda.
    def perbarui_total_bayar(self):
        pokok_bunga = self.spnNominalPokokBunga.value()
        denda = self.spnNominalDenda.value() if self.chkBayarDenda.isChecked() else 0.0
        self.txtTotalBayarAngsuran.setText(format_rupiah(pokok_bunga + denda))

    # Mengambil persentase tarif denda dari pinjaman aktif terkait
    #Ambil tarif denda (%) dari angsuran terpilih atau ID Pinjaman yang diinput.
    def _ambil_tarif_denda_aktif(self):
        if self.angsuran_terpilih and self.angsuran_terpilih.get("tarif_denda") is not None:
            return float(self.angsuran_terpilih.get("tarif_denda") or 0)
        pinj = self.angsuran_model.get_tarif_denda_by_pinjaman(self.txtAngsuranIdPinjaman.text())
        if pinj:
            self.txtAngsuranNamaAnggota.setText(str(pinj["nama_anggota"]))
            return float(pinj["tarif_denda"] or 0)
        return None

    # Menghitung jumlah hari keterlambatan otomatis berdasarkan tanggal bayar dan jatuh tempo
    #Hitung hari terlambat dan denda otomatis saat tanggal bayar berubah.
    def hitung_otomatis_denda(self):
        if self.angsuran_terpilih and self.angsuran_terpilih.get("tgl_jatuh_tempo"):
            q_jt = self._to_qdate(self.angsuran_terpilih["tgl_jatuh_tempo"])
            hari = max(0, q_jt.daysTo(self.dateBayarAngsuran.date()))
            self.spnHariTerlambat.blockSignals(True)
            self.spnHariTerlambat.setValue(hari)
            self.spnHariTerlambat.blockSignals(False)
        self._perbarui_denda_dari_hari()

    # Menghitung nominal denda dari jumlah hari keterlambatan dan tarif denda
    #Perbarui nominal denda, checkbox denda, dan total bayar otomatis.
    def _perbarui_denda_dari_hari(self):
        tarif_denda = self._ambil_tarif_denda_aktif()
        if tarif_denda is None:
            self.perbarui_total_bayar()
            return

        hari = self.spnHariTerlambat.value()
        nominal = self.spnNominalPokokBunga.value()
        denda = round(nominal * (tarif_denda / 100.0) * hari, 0)

        self.spnNominalDenda.blockSignals(True)
        self.spnNominalDenda.setValue(denda)
        self.spnNominalDenda.blockSignals(False)

        self.chkBayarDenda.blockSignals(True)
        self.chkBayarDenda.setChecked(denda > 0)
        self.chkBayarDenda.blockSignals(False)

        self.perbarui_total_bayar()

    # Mengosongkan form pembayaran angsuran dan menghapus pilihan tabel
    #Kembalikan form pembayaran angsuran ke keadaan kosong awal.
    def reset_form_angsuran(self):
        self.angsuran_terpilih = None
        self.txtAngsuranId.clear()
        self.txtAngsuranIdPinjaman.clear()
        self.txtAngsuranNamaAnggota.clear()
        self.spnAngsuranKe.setValue(1)
        self.dateBayarAngsuran.blockSignals(True)
        self.dateBayarAngsuran.setDate(QtCore.QDate.currentDate())
        self.dateBayarAngsuran.blockSignals(False)
        self.spnNominalPokokBunga.setValue(0)
        self.spnHariTerlambat.setValue(0)
        self.spnNominalDenda.setValue(0)
        self.txtTotalBayarAngsuran.setText("Rp 0")
        self.chkBayarDenda.setChecked(False)
        self.tblAngsuran.clearSelection()

    # Mencatat pelunasan pembayaran angsuran terpilih ke database
    #Validasi angsuran belum lunas lalu simpan pembayaran dan sinkronkan status pinjaman.
    def catat_bayar_angsuran(self):
        if not self.angsuran_terpilih:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih jadwal angsuran pada tabel terlebih dahulu!")
            return
        if self.angsuran_terpilih["status"] == "lunas":
            QtWidgets.QMessageBox.information(self, "Info", "Angsuran ini sudah berstatus Lunas.")
            return

        tgl_bayar = self.dateBayarAngsuran.date().toString("yyyy-MM-dd")
        nominal = self.spnNominalPokokBunga.value()
        hari = self.spnHariTerlambat.value()
        denda = self.spnNominalDenda.value()
        bayar_denda = self.chkBayarDenda.isChecked()

        try:
            self.angsuran_model.catat_bayar(
                self.angsuran_terpilih["id_angsuran"],
                tgl_bayar,
                nominal,
                hari,
                denda,
                bayar_denda,
                self.id_petugas,
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Pembayaran angsuran berhasil dicatat.")
            self.reset_form_angsuran()
            self.muat_tabel_angsuran()
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal mencatat pembayaran:\n{exc}")

    # Memperbarui data koreksi denda atau keterlambatan pada angsuran terpilih
    #Simpan perubahan data angsuran terpilih dengan status tetap lunas atau terlambat/belum lunas.
    def ubah_angsuran(self):
        if not self.angsuran_terpilih:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih angsuran pada tabel terlebih dahulu!")
            return

        tgl_bayar = self.dateBayarAngsuran.date().toString("yyyy-MM-dd")
        nominal = self.spnNominalPokokBunga.value()
        hari = self.spnHariTerlambat.value()
        denda = self.spnNominalDenda.value()
        bayar_denda = self.chkBayarDenda.isChecked()
        total_bayar = nominal + (denda if bayar_denda else 0.0)
        if self.angsuran_terpilih["status"] == "lunas":
            status = "lunas"
        elif denda > 0 or hari > 0:
            status = "terlambat"
        else:
            status = "belum_lunas"

        try:
            self.angsuran_model.update_data(
                self.angsuran_terpilih["id_angsuran"],
                self.angsuran_terpilih["angsuran_ke"],
                tgl_bayar,
                hari,
                denda,
                bayar_denda,
                total_bayar,
                status,
                self.id_petugas,
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Data angsuran berhasil diperbarui.")
            self.reset_form_angsuran()
            self.muat_tabel_angsuran()
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal mengubah data angsuran:\n{exc}")
