from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import tampilkan_pesan_detail
from model.connectiondb import format_rupiah, format_tanggal


#Controller menu Riwayat Transaksi pada halaman Anggota.
class AnggotaRiwayatTransaksiMixin:

    # Inisialisasi periode default, filter, live search, dan tombol detail transaksi
    #Hubungkan seluruh kontrol pencarian, filter tanggal, dan detail riwayat transaksi.
    def _init_anggota_riwayat_transaksi(self):
        tahun_ini = QtCore.QDate.currentDate().year()
        self.dtTransDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dtTransSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        self.btnFilterTransaksi.clicked.connect(self.muat_riwayat_transaksi)
        self.txtCariTransaksi.textChanged.connect(lambda _t: self.muat_riwayat_transaksi())
        self.txtCariTransaksi.returnPressed.connect(self.muat_riwayat_transaksi)
        self.cmbJenisTransaksi.currentIndexChanged.connect(lambda _i: self.muat_riwayat_transaksi())
        self.btnResetTransaksi.clicked.connect(self.reset_filter_transaksi)
        self.btnDetailTransaksi.clicked.connect(self.lihat_detail_transaksi)

    # Mengembalikan filter Riwayat Transaksi ke default dan memuat ulang tabel
    #Reset pencarian, jenis transaksi, dan rentang tanggal ke default lalu muat ulang.
    def reset_filter_transaksi(self):
        tahun_ini = QtCore.QDate.currentDate().year()
        for w in (self.txtCariTransaksi, self.cmbJenisTransaksi, self.dtTransDari, self.dtTransSampai):
            w.blockSignals(True)
        self.txtCariTransaksi.clear()
        self.cmbJenisTransaksi.setCurrentIndex(0)
        self.dtTransDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dtTransSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        for w in (self.txtCariTransaksi, self.cmbJenisTransaksi, self.dtTransDari, self.dtTransSampai):
            w.blockSignals(False)
        self.muat_riwayat_transaksi()

    # Memuat ringkasan simpanan dan daftar riwayat transaksi anggota ke tabel
    #Ambil ringkasan saldo & riwayat transaksi anggota sesuai filter lalu isi tabel.
    def muat_riwayat_transaksi(self):
        try:
            ringkasan = self.simpanan_model.get_ringkasan_simpanan_anggota(self.id_anggota)
            self.lblValTransMasuk.setText(format_rupiah(ringkasan["total_masuk"]))
            self.lblValTransKeluar.setText(format_rupiah(ringkasan["total_keluar"]))
            self.lblValTransSaldo.setText(format_rupiah(ringkasan["saldo_total"]))

            tgl_dari = self.dtTransDari.date().toString("yyyy-MM-dd")
            tgl_sampai = self.dtTransSampai.date().toString("yyyy-MM-dd")
            jenis = self.cmbJenisTransaksi.currentText()
            keyword = self.txtCariTransaksi.text()
            rows = self.simpanan_model.get_riwayat_anggota(
                self.id_anggota, tgl_dari, tgl_sampai, jenis, keyword
            )

            self.tblRiwayatTransaksi.setRowCount(0)
            for r in rows:
                row = self.tblRiwayatTransaksi.rowCount()
                self.tblRiwayatTransaksi.insertRow(row)
                vals = [
                    str(r["kode"]),
                    format_tanggal(r["tanggal"]),
                    str(r["jenis_transaksi"]),
                    format_rupiah(r["nominal"]),
                    format_rupiah(r["saldo_sebelum"]) if r["saldo_sebelum"] is not None else "-",
                    format_rupiah(r["saldo_sesudah"]) if r["saldo_sesudah"] is not None else "-",
                    str(r["keterangan"] or "-"),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, r)
                    elif col in (3, 4, 5):
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    self.tblRiwayatTransaksi.setItem(row, col, item)

            self.lblTotalBarisTransaksi.setText(f"Menampilkan {len(rows)} transaksi")
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat riwayat transaksi:\n{exc}")

    # Menampilkan popup detail transaksi untuk baris yang dipilih pada tabel
    #Tampilkan detail lengkap transaksi yang sedang dipilih pada popup informasi.
    def lihat_detail_transaksi(self):
        row = self.tblRiwayatTransaksi.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih baris transaksi pada tabel terlebih dahulu!")
            return
        r = self.tblRiwayatTransaksi.item(row, 0).data(QtCore.Qt.UserRole)
        if not r:
            return
        rows = [
            ("Kode Transaksi", r["kode"]),
            ("Tanggal", format_tanggal(r["tanggal"])),
            ("Jenis", r["jenis_transaksi"]),
            ("Nominal", format_rupiah(r["nominal"])),
            ("Saldo Sebelum", format_rupiah(r["saldo_sebelum"]) if r["saldo_sebelum"] is not None else "-"),
            ("Saldo Sesudah", format_rupiah(r["saldo_sesudah"]) if r["saldo_sesudah"] is not None else "-"),
            ("Keterangan", r["keterangan"] or "-"),
        ]
        tampilkan_pesan_detail(self, "Detail Transaksi", rows)
