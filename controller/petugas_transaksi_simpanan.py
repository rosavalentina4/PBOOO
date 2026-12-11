from PyQt5 import QtCore, QtWidgets

from model.connectiondb import format_rupiah, format_tanggal


KATEGORI_MAP = {
    "Simpanan Wajib": "wajib",
    "Simpanan Sukarela": "sukarela",
    "Simpanan Pokok": "pokok",
}


#Controller menu Transaksi Simpanan pada halaman Petugas.
class PetugasTransaksiSimpananMixin:

    # Inisialisasi filter periode, live search, tombol Muat Ulang, dan form transaksi simpanan
    #Hubungkan filter periode, pencarian, Muat Ulang, cek saldo, dan simpan transaksi.
    def _init_petugas_transaksi_simpanan(self):
        tahun_ini = QtCore.QDate.currentDate().year()
        self.dateSimpananDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dateSimpananSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        self.dateSimpananDari.dateChanged.connect(lambda _d: self.muat_tabel_simpanan())
        self.dateSimpananSampai.dateChanged.connect(lambda _d: self.muat_tabel_simpanan())
        self.btnFilterSimpanan.clicked.connect(self.muat_ulang_simpanan)
        self.txtCariSimpanan.textChanged.connect(lambda _t: self.muat_tabel_simpanan())
        self.txtCariSimpanan.returnPressed.connect(self.muat_tabel_simpanan)
        self.cmbFilterJenisSimpanan.currentIndexChanged.connect(lambda _i: self.muat_tabel_simpanan())
        self.btnCekSaldoAnggota.clicked.connect(self.cek_saldo_anggota)
        self.btnSimpanTransaksiSimpanan.clicked.connect(self.simpan_transaksi_simpanan)
        self.btnResetSimpanan.clicked.connect(self.reset_form_simpanan)

    # Mengembalikan seluruh filter Transaksi Simpanan Petugas ke default dan memuat ulang data
    #Reset tanggal, jenis simpanan, dan kolom pencarian ke default lalu refresh tabel.
    def muat_ulang_simpanan(self):
        tahun_ini = QtCore.QDate.currentDate().year()
        for w in (self.dateSimpananDari, self.dateSimpananSampai, self.cmbFilterJenisSimpanan, self.txtCariSimpanan):
            w.blockSignals(True)
        self.dateSimpananDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dateSimpananSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        self.cmbFilterJenisSimpanan.setCurrentIndex(0)
        self.txtCariSimpanan.clear()
        for w in (self.dateSimpananDari, self.dateSimpananSampai, self.cmbFilterJenisSimpanan, self.txtCariSimpanan):
            w.blockSignals(False)
        self.muat_tabel_simpanan()

    # Memuat data riwayat transaksi simpanan ke dalam tabel
    #Ambil transaksi simpanan sesuai periode, jenis, & kata kunci lalu isi tabel.
    def muat_tabel_simpanan(self):
        try:
            tgl_dari = self.dateSimpananDari.date().toString("yyyy-MM-dd")
            tgl_sampai = self.dateSimpananSampai.date().toString("yyyy-MM-dd")
            jenis = self.cmbFilterJenisSimpanan.currentText()
            keyword = self.txtCariSimpanan.text()
            rows = self.simpanan_model.select_data_tabel(tgl_dari, tgl_sampai, jenis, keyword)

            self.tblTransaksiSimpanan.setRowCount(0)
            for r in rows:
                row = self.tblTransaksiSimpanan.rowCount()
                self.tblTransaksiSimpanan.insertRow(row)
                vals = [
                    str(r["kode_transaksi"]),
                    format_tanggal(r["tanggal"]),
                    f"{r['kode_anggota']} - {r['nama_anggota']}",
                    f"{r['jenis'].capitalize()} ({r['kategori'].capitalize()})",
                    format_rupiah(r["nominal"]),
                    format_rupiah(r["saldo_sesudah"]),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col in (4, 5):
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    self.tblTransaksiSimpanan.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat transaksi simpanan:\n{exc}")

    # Mencari data anggota berdasarkan ID/kode dan menampilkan saldo simpanan saat ini
    #Ambil informasi nama dan total saldo simpanan anggota dari input ID Anggota.
    def cek_saldo_anggota(self):
        kode_input = self.txtSimpananIdAnggota.text().strip()
        if not kode_input:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Masukkan ID Anggota (contoh: AGT-001 atau 1)!")
            return
        try:
            data = self.anggota_model.get_by_kode_or_id(kode_input)
            if not data:
                self.anggota_simpanan_terpilih = None
                self.txtSimpananNamaAnggota.clear()
                self.txtSimpananSaldoSaatIni.clear()
                QtWidgets.QMessageBox.warning(self, "Tidak Ditemukan", "ID Anggota tidak ditemukan.")
                return
            self.anggota_simpanan_terpilih = data
            self.txtSimpananIdAnggota.setText(str(data["kode_anggota"]))
            self.txtSimpananNamaAnggota.setText(str(data["nama_lengkap"]))
            self.txtSimpananSaldoSaatIni.setText(format_rupiah(data["saldo_total"]))
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal mencari anggota:\n{exc}")

    # Mengosongkan seluruh isian form transaksi simpanan
    #Bersihkan form pencatatan transaksi setoran/penarikan simpanan.
    def reset_form_simpanan(self):
        self.anggota_simpanan_terpilih = None
        self.txtSimpananIdTrx.clear()
        self.txtSimpananIdAnggota.clear()
        self.txtSimpananNamaAnggota.clear()
        self.txtSimpananSaldoSaatIni.clear()
        self.cmbJenisSimpanan.setCurrentIndex(0)
        self.cmbKategoriSimpanan.setCurrentIndex(0)
        self.spnNominalSimpanan.setValue(0)
        self.txtSimpananKeterangan.clear()

    # Menyimpan transaksi setoran atau penarikan simpanan anggota
    #Validasi anggota aktif & nominal transaksi lalu catat ke database.
    def simpan_transaksi_simpanan(self):
        kode_input = self.txtSimpananIdAnggota.text().strip()
        if not kode_input:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Masukkan ID Anggota terlebih dahulu!")
            return

        if not self.anggota_simpanan_terpilih or (
            self.anggota_simpanan_terpilih["kode_anggota"].upper() != kode_input.upper()
            and str(self.anggota_simpanan_terpilih["id_anggota"]) != kode_input
        ):
            self.cek_saldo_anggota()
            if not self.anggota_simpanan_terpilih:
                return

        if self.anggota_simpanan_terpilih["status"] != "aktif":
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Status anggota tidak aktif!")
            return

        nominal = self.spnNominalSimpanan.value()
        if nominal <= 0:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nominal transaksi harus lebih dari Rp 0!")
            return

        jenis = self.cmbJenisSimpanan.currentText().strip().lower()
        kategori = KATEGORI_MAP.get(self.cmbKategoriSimpanan.currentText(), "wajib")
        keterangan = self.txtSimpananKeterangan.text().strip()

        try:
            self.simpanan_model.insert_transaksi(
                self.anggota_simpanan_terpilih["id_anggota"],
                self.id_petugas,
                jenis,
                kategori,
                nominal,
                keterangan,
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Transaksi simpanan berhasil disimpan.")
            self.reset_form_simpanan()
            self.muat_tabel_simpanan()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))
