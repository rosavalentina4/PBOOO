from PyQt5 import QtCore, QtWidgets

from model.connectiondb import format_rupiah, format_tanggal


#Controller menu Transaksi Simpanan (Mode Lihat) pada halaman Admin.
class AdminTransaksiSimpananMixin:

    # Inisialisasi filter tanggal, jenis transaksi, live search, dan tombol Muat Ulang
    #Hubungkan seluruh kontrol filter dan pencarian pada menu Transaksi Simpanan Admin.
    def _init_admin_transaksi_simpanan(self):
        tahun_ini = QtCore.QDate.currentDate().year()
        self.dateTransaksiDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dateTransaksiSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        self.dateTransaksiDari.dateChanged.connect(lambda _d: self.muat_tabel_transaksi())
        self.dateTransaksiSampai.dateChanged.connect(lambda _d: self.muat_tabel_transaksi())
        self.btnFilterTransaksi.clicked.connect(self.muat_ulang_transaksi)
        self.txtCariTransaksi.textChanged.connect(lambda _t: self.muat_tabel_transaksi())
        self.txtCariTransaksi.returnPressed.connect(self.muat_tabel_transaksi)
        self.cmbJenisTransaksi.currentIndexChanged.connect(lambda _i: self.muat_tabel_transaksi())
        self.cmbKategoriTransaksi.currentIndexChanged.connect(lambda _i: self.muat_tabel_transaksi())
        self.muat_dropdown_kategori_admin()

    def muat_dropdown_kategori_admin(self):
        try:
            terpilih = self.cmbKategoriTransaksi.currentData()
            daftar = self.param_simpanan_model.get_semua()
            self.cmbKategoriTransaksi.blockSignals(True)
            self.cmbKategoriTransaksi.clear()
            self.cmbKategoriTransaksi.addItem("Semua Kategori", None)
            idx_pilih = 0
            for idx, p in enumerate(daftar, start=1):
                self.cmbKategoriTransaksi.addItem(str(p["nama_parameter"]), str(p["kode_kategori"]))
                if terpilih and str(p["kode_kategori"]) == str(terpilih):
                    idx_pilih = idx
            self.cmbKategoriTransaksi.setCurrentIndex(idx_pilih)
            self.cmbKategoriTransaksi.blockSignals(False)
        except Exception:
            self.cmbKategoriTransaksi.blockSignals(False)

    # Mengembalikan seluruh filter transaksi simpanan ke setelan default dan memuat ulang data
    #Reset tanggal, jenis transaksi, dan pencarian ke default lalu muat ulang tabel.
    def muat_ulang_transaksi(self):
        tahun_ini = QtCore.QDate.currentDate().year()
        for w in (self.dateTransaksiDari, self.dateTransaksiSampai, self.cmbJenisTransaksi, self.cmbKategoriTransaksi, self.txtCariTransaksi):
            w.blockSignals(True)
        self.dateTransaksiDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dateTransaksiSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        self.cmbJenisTransaksi.setCurrentIndex(0)
        self.cmbKategoriTransaksi.setCurrentIndex(0)
        self.txtCariTransaksi.clear()
        for w in (self.dateTransaksiDari, self.dateTransaksiSampai, self.cmbJenisTransaksi, self.cmbKategoriTransaksi, self.txtCariTransaksi):
            w.blockSignals(False)
        self.muat_dropdown_kategori_admin()
        self.muat_tabel_transaksi()

    # Memuat data riwayat transaksi simpanan dan ringkasan total setoran/penarikan
    #Ambil riwayat transaksi simpanan sesuai filter lalu tampilkan pada tabel Admin.
    def muat_tabel_transaksi(self):
        try:
            tgl_dari = self.dateTransaksiDari.date().toString("yyyy-MM-dd")
            tgl_sampai = self.dateTransaksiSampai.date().toString("yyyy-MM-dd")
            jenis = self.cmbJenisTransaksi.currentText()
            kategori = self.cmbKategoriTransaksi.currentData() or "Semua Kategori"
            keyword = self.txtCariTransaksi.text()
            rows = self.simpanan_model.select_data_tabel(tgl_dari, tgl_sampai, jenis, kategori, keyword)

            self.tblTransaksi.setRowCount(0)
            total_setoran = 0.0
            total_penarikan = 0.0

            for r in rows:
                row = self.tblTransaksi.rowCount()
                self.tblTransaksi.insertRow(row)
                nom = float(r["nominal"] or 0)
                if r["jenis"] == "setoran":
                    total_setoran += nom
                else:
                    total_penarikan += nom

                vals = [
                    str(r["kode_transaksi"]),
                    format_tanggal(r["tanggal"]),
                    str(r["kode_anggota"]),
                    str(r["nama_anggota"]),
                    str(r["jenis"]).capitalize(),
                    str(r.get("nama_kategori") or r["kategori"]).strip(),
                    format_rupiah(nom),
                    format_rupiah(r["saldo_sesudah"]),
                    str(r["nama_petugas"]),
                    str(r["keterangan"] or "-"),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col in (6, 7):
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    self.tblTransaksi.setItem(row, col, item)

            self.lblTotalTransaksi.setText(
                f"Total Transaksi: {len(rows)}  |  Total Setoran: {format_rupiah(total_setoran)}  |  "
                f"Total Penarikan: {format_rupiah(total_penarikan)}"
            )
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat transaksi:\n{exc}")
