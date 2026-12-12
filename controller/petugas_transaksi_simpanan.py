from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import tampilkan_pesan_detail
from model.connectiondb import format_rupiah, format_tanggal


KATEGORI_MAP = {
    "Simpanan Wajib": "wajib",
    "Simpanan Sukarela": "sukarela",
    "Simpanan Pokok": "pokok",
}


#Controller menu Transaksi Simpanan pada halaman Petugas.
class PetugasTransaksiSimpananMixin:

    # Inisialisasi filter periode, live search, tombol Muat Ulang, dan form transaksi simpanan
    #Hubungkan filter periode, pencarian, Muat Ulang, dropdown anggota, cek saldo, dan simpan transaksi.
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
        self.cmbSimpananNamaAnggota.currentIndexChanged.connect(self._on_pilih_anggota_simpanan)
        self.btnCekSaldoAnggota.clicked.connect(self.cek_saldo_anggota)
        self.btnSimpanTransaksiSimpanan.clicked.connect(self.simpan_transaksi_simpanan)
        self.btnResetSimpanan.clicked.connect(self.reset_form_simpanan)

    # Memuat daftar anggota aktif terdaftar ke dropdown Nama Anggota form simpanan
    #Isi dropdown hanya dengan anggota aktif dan pertahankan pilihan sebelumnya bila masih aktif.
    def muat_dropdown_anggota_simpanan(self):
        try:
            terpilih_sebelumnya = self.cmbSimpananNamaAnggota.currentData()
            id_sebelumnya = int(terpilih_sebelumnya["id_anggota"]) if terpilih_sebelumnya else None

            daftar = self.anggota_model.get_daftar_aktif()
            self.cmbSimpananNamaAnggota.blockSignals(True)
            self.cmbSimpananNamaAnggota.clear()
            self.cmbSimpananNamaAnggota.addItem("-- Pilih Nama Anggota --", None)

            indeks_pilih = 0
            for idx, m in enumerate(daftar, start=1):
                self.cmbSimpananNamaAnggota.addItem(str(m["nama_lengkap"]), m)
                self.cmbSimpananNamaAnggota.setItemData(
                    idx, f"{m['kode_anggota']} - {m['nama_lengkap']}", QtCore.Qt.ToolTipRole
                )
                if id_sebelumnya is not None and int(m["id_anggota"]) == id_sebelumnya:
                    indeks_pilih = idx

            self.cmbSimpananNamaAnggota.setCurrentIndex(indeks_pilih)
            self.cmbSimpananNamaAnggota.blockSignals(False)
            self._on_pilih_anggota_simpanan()
        except Exception as exc:
            self.cmbSimpananNamaAnggota.blockSignals(False)
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat daftar anggota aktif:\n{exc}")

    # Mengisi otomatis ID anggota sesuai pilihan dropdown Nama Anggota
    #Perbarui state anggota_simpanan_terpilih dan kolom ID Anggota saat dropdown berubah.
    def _on_pilih_anggota_simpanan(self):
        data = self.cmbSimpananNamaAnggota.currentData()
        if not data:
            self.anggota_simpanan_terpilih = None
            self.txtSimpananIdAnggota.clear()
            return
        self.anggota_simpanan_terpilih = data
        self.txtSimpananIdAnggota.setText(str(data["kode_anggota"]))

    # Mengembalikan seluruh filter Transaksi Simpanan Petugas ke default dan memuat ulang data
    #Reset tanggal, jenis simpanan, dan kolom pencarian ke default lalu refresh tabel & dropdown.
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
        self.muat_dropdown_anggota_simpanan()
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
                    str(r["kode_anggota"]),
                    str(r["nama_anggota"]),
                    f"{r['jenis'].capitalize()} ({r['kategori'].capitalize()})",
                    format_rupiah(r["nominal"]),
                    format_rupiah(r["saldo_sesudah"]),
                    str(r["keterangan"] or "-"),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col in (5, 6):
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    self.tblTransaksiSimpanan.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat transaksi simpanan:\n{exc}")

    # Menampilkan rincian saldo simpanan anggota terpilih (Pokok, Wajib, Sukarela, Total) dalam popup
    #Ambil saldo terkini anggota dari database lalu tampilkan dialog rincian saldo.
    def cek_saldo_anggota(self):
        dipilih = self.cmbSimpananNamaAnggota.currentData()
        if not dipilih:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Pilih Nama Anggota terlebih dahulu!")
            return
        try:
            data = self.anggota_model.get_by_kode_or_id(dipilih["id_anggota"])
            if not data:
                self.anggota_simpanan_terpilih = None
                self.txtSimpananIdAnggota.clear()
                QtWidgets.QMessageBox.warning(self, "Tidak Ditemukan", "Data anggota tidak ditemukan.")
                return
            self.anggota_simpanan_terpilih = data
            self.txtSimpananIdAnggota.setText(str(data["kode_anggota"]))
            rows = [
                ("ID Anggota", data["kode_anggota"]),
                ("Nama Anggota", data["nama_lengkap"]),
                ("Status", str(data["status"]).capitalize()),
                ("Simpanan Pokok", format_rupiah(data["saldo_pokok"])),
                ("Simpanan Wajib", format_rupiah(data["saldo_wajib"])),
                ("Simpanan Sukarela", format_rupiah(data["saldo_sukarela"])),
                ("Total Saldo Simpanan", format_rupiah(data["saldo_total"])),
            ]
            tampilkan_pesan_detail(self, "Rincian Saldo Simpanan Anggota", rows)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memeriksa saldo anggota:\n{exc}")

    # Mengosongkan seluruh isian form transaksi simpanan
    #Bersihkan form pencatatan transaksi setoran/penarikan simpanan.
    def reset_form_simpanan(self):
        self.anggota_simpanan_terpilih = None
        self.txtSimpananIdTrx.clear()
        self.cmbSimpananNamaAnggota.setCurrentIndex(0)
        self.txtSimpananIdAnggota.clear()
        self.cmbJenisSimpanan.setCurrentIndex(0)
        self.cmbKategoriSimpanan.setCurrentIndex(0)
        self.spnNominalSimpanan.setValue(0)
        self.txtSimpananKeterangan.clear()

    # Menyimpan transaksi setoran atau penarikan simpanan anggota
    #Validasi anggota aktif & nominal transaksi lalu catat ke database.
    def simpan_transaksi_simpanan(self):
        dipilih = self.cmbSimpananNamaAnggota.currentData()
        if not dipilih:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Pilih Nama Anggota terlebih dahulu!")
            return

        try:
            anggota_terkini = self.anggota_model.get_by_kode_or_id(dipilih["id_anggota"])
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memverifikasi data anggota:\n{exc}")
            return

        if not anggota_terkini:
            QtWidgets.QMessageBox.warning(self, "Tidak Ditemukan", "Data anggota tidak ditemukan.")
            return
        if anggota_terkini["status"] != "aktif":
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Status anggota tidak aktif!")
            self.muat_dropdown_anggota_simpanan()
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
                anggota_terkini["id_anggota"],
                self.id_petugas,
                jenis,
                kategori,
                nominal,
                keterangan,
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Transaksi simpanan berhasil disimpan.")
            self.reset_form_simpanan()
            self.muat_dropdown_anggota_simpanan()
            self.muat_tabel_simpanan()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))
