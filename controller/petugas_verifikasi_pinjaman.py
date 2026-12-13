from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import tampilkan_pesan_detail, terapkan_warna_status
from model.connectiondb import format_rupiah, format_tanggal


#Controller menu Verifikasi Pengajuan Pinjaman pada halaman Petugas.
class PetugasVerifikasiPinjamanMixin:

    # Inisialisasi tanggal mulai angsuran, filter, tabel, dan tombol verifikasi
    #Hubungkan seluruh kontrol pencarian, filter status, dan aksi verifikasi pinjaman.
    def _init_petugas_verifikasi_pinjaman(self):
        self.dateMulaiAngsuran.setDate(QtCore.QDate.currentDate().addMonths(1))
        self.btnRefreshPengajuan.clicked.connect(self.muat_ulang_pengajuan)
        self.txtCariPengajuan.textChanged.connect(lambda _t: self.muat_tabel_pengajuan())
        self.txtCariPengajuan.returnPressed.connect(self.muat_tabel_pengajuan)
        self.cmbFilterStatusPengajuan.currentIndexChanged.connect(lambda _i: self.muat_tabel_pengajuan())
        self.tblPengajuan.itemSelectionChanged.connect(self.pilih_pengajuan)
        self.btnLihatDataAnggota.clicked.connect(self.cek_data_anggota_pengajuan)
        self.btnSetujuiPinjaman.clicked.connect(self.setujui_pengajuan)
        self.btnTolakPinjaman.clicked.connect(self.tolak_pengajuan)

    # Mengembalikan filter verifikasi pinjaman ke default dan memuat ulang tabel
    #Reset pencarian & filter status pengajuan ke default lalu muat ulang tabel.
    def muat_ulang_pengajuan(self):
        self.txtCariPengajuan.blockSignals(True)
        self.cmbFilterStatusPengajuan.blockSignals(True)
        self.txtCariPengajuan.clear()
        self.cmbFilterStatusPengajuan.setCurrentIndex(0)
        self.txtCariPengajuan.blockSignals(False)
        self.cmbFilterStatusPengajuan.blockSignals(False)
        self.muat_tabel_pengajuan()

    # Memuat daftar pengajuan pinjaman anggota ke tabel verifikasi
    #Ambil daftar pengajuan pinjaman sesuai kata kunci & status lalu tampilkan di tabel.
    def muat_tabel_pengajuan(self):
        try:
            keyword = self.txtCariPengajuan.text()
            status = self.cmbFilterStatusPengajuan.currentText()
            rows = self.pengajuan_model.select_data_tabel(status, keyword)

            self._reset_panel_verifikasi()
            self.tblPengajuan.setRowCount(0)
            for r in rows:
                row = self.tblPengajuan.rowCount()
                self.tblPengajuan.insertRow(row)
                vals = [
                    str(r["kode_pengajuan"]),
                    format_tanggal(r["tanggal_pengajuan"]),
                    str(r["kode_anggota"]),
                    str(r["nama_anggota"]),
                    format_rupiah(r["jumlah"]),
                    f"{int(r['tenor'])} bln",
                    str(r["status"]).capitalize(),
                    str(r.get("keperluan") or "-"),
                    str(r.get("catatan_petugas") or "-"),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, r)
                    elif col == 4:
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col == 6:
                        terapkan_warna_status(item, text)
                    self.tblPengajuan.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat data pengajuan:\n{exc}")

    # Mengisi panel detail verifikasi dari baris pengajuan yang dipilih
    #Tampilkan rincian pengajuan pinjaman terpilih pada panel verifikasi.
    def pilih_pengajuan(self):
        row = self.tblPengajuan.currentRow()
        if row < 0 or not self.tblPengajuan.selectionModel().hasSelection():
            return
        data = self.tblPengajuan.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        self.pengajuan_terpilih = data
        self.txtVerifIdPengajuan.setText(str(data["kode_pengajuan"]))
        self.txtVerifAnggota.setText(str(data["kode_anggota"]))
        self.txtVerifNamaAnggota.setText(str(data["nama_anggota"]))
        self.txtVerifNominal.setText(format_rupiah(data["jumlah"]))
        self.txtVerifTenor.setText(f"{int(data['tenor'])} bulan • {float(data['suku_bunga']):.2f}%")
        self.txtVerifAngsuranEst.setText(format_rupiah(data["est_angsuran"]))
        self.txtVerifKeperluan.setPlainText(str(data["keperluan"] or ""))
        self.txtVerifCatatan.setPlainText(str(data["catatan_petugas"] or ""))
        if data.get("tanggal_mulai_angsuran"):
            self.dateMulaiAngsuran.setDate(self._to_qdate(data["tanggal_mulai_angsuran"]))
        else:
            self.dateMulaiAngsuran.setDate(QtCore.QDate.currentDate().addMonths(1))

        sudah_diverifikasi = str(data.get("status", "")).strip().lower() != "menunggu"
        self._atur_mode_verifikasi(read_only=sudah_diverifikasi)

    # Mengatur mode read-only pada form detail serta status aktif tombol verifikasi
    #Kunci input detail & nonaktifkan tombol Setujui/Tolak jika pengajuan sudah diverifikasi/dibatalkan.
    def _atur_mode_verifikasi(self, read_only=False):
        self.dateMulaiAngsuran.setReadOnly(read_only)
        self.dateMulaiAngsuran.setCalendarPopup(not read_only)
        self.dateMulaiAngsuran.setButtonSymbols(
            QtWidgets.QAbstractSpinBox.NoButtons
            if read_only
            else QtWidgets.QAbstractSpinBox.UpDownArrows
        )
        self.txtVerifKeperluan.setReadOnly(True)
        self.txtVerifCatatan.setReadOnly(read_only)
        self.btnSetujuiPinjaman.setEnabled(not read_only)
        self.btnTolakPinjaman.setEnabled(not read_only)

    # Mengosongkan panel verifikasi pengajuan pinjaman
    #Bersihkan seluruh field panel verifikasi setelah proses persetujuan/penolakan.
    def _reset_panel_verifikasi(self):
        self.pengajuan_terpilih = None
        self._atur_mode_verifikasi(read_only=False)
        self.txtVerifIdPengajuan.clear()
        self.txtVerifAnggota.clear()
        self.txtVerifNamaAnggota.clear()
        self.txtVerifNominal.clear()
        self.txtVerifTenor.clear()
        self.txtVerifAngsuranEst.clear()
        self.txtVerifKeperluan.clear()
        self.txtVerifCatatan.clear()
        self.dateMulaiAngsuran.setDate(QtCore.QDate.currentDate().addMonths(1))

    # Menampilkan ringkasan profil, simpanan, dan pinjaman aktif pemohon
    #Buka popup informasi anggota pemohon untuk pertimbangan verifikasi.
    def cek_data_anggota_pengajuan(self):
        if not self.pengajuan_terpilih:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih pengajuan pinjaman terlebih dahulu!")
            return
        try:
            info = self.anggota_model.get_ringkasan_cek_anggota(self.pengajuan_terpilih["id_anggota"])
            if not info:
                QtWidgets.QMessageBox.warning(self, "Info", "Data anggota tidak ditemukan.")
                return
            rows = [
                ("ID Anggota", info["kode_anggota"]),
                ("Nama Lengkap", info["nama_lengkap"]),
                ("NIK", info["nik"]),
                ("No. HP", info["no_hp"]),
                ("Alamat", info["alamat"] or "-"),
                ("Tgl Bergabung", format_tanggal(info["tgl_bergabung"])),
                ("Status Anggota", str(info["status"]).capitalize()),
                ("Total Simpanan", format_rupiah(info["saldo_total"])),
                ("Pinjaman Aktif", f"{info['jml_pinjaman_aktif']} pinjaman"),
                ("Sisa Kewajiban", format_rupiah(info["total_sisa_pinjaman"])),
            ]
            tampilkan_pesan_detail(self, "Informasi Anggota Pemohon", rows)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memeriksa data anggota:\n{exc}")

    # Menyetujui pengajuan pinjaman dan menghasilkan jadwal angsuran bulanan
    #Validasi status Menunggu, konfirmasi petugas, lalu setujui pengajuan & buat angsuran.
    def setujui_pengajuan(self):
        if not self.pengajuan_terpilih:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih pengajuan pada tabel terlebih dahulu!")
            return
        if self.pengajuan_terpilih["status"] != "menunggu":
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pengajuan ini sudah diverifikasi/dibatalkan.")
            return

        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi Persetujuan",
            f"Setujui pengajuan {self.pengajuan_terpilih['kode_pengajuan']} sebesar "
            f"{format_rupiah(self.pengajuan_terpilih['jumlah'])} dan buat jadwal angsuran?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply != QtWidgets.QMessageBox.Yes:
            return

        tgl_mulai = self.dateMulaiAngsuran.date().toString("yyyy-MM-dd")
        catatan = self.txtVerifCatatan.toPlainText().strip()
        try:
            self.pengajuan_model.setujui_pengajuan(
                self.pengajuan_terpilih["id_pengajuan"],
                self.id_petugas,
                tgl_mulai,
                catatan,
            )
            QtWidgets.QMessageBox.information(
                self,
                "Berhasil",
                "Pengajuan disetujui dan jadwal angsuran telah dibuat.",
            )
            self._reset_panel_verifikasi()
            self.muat_tabel_pengajuan()
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal menyetujui pengajuan:\n{exc}")

    # Menolak pengajuan pinjaman beserta alasan penolakan pada catatan petugas
    #Validasi catatan penolakan, konfirmasi petugas, lalu ubah status menjadi ditolak.
    def tolak_pengajuan(self):
        if not self.pengajuan_terpilih:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih pengajuan pada tabel terlebih dahulu!")
            return
        if self.pengajuan_terpilih["status"] != "menunggu":
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pengajuan ini sudah diverifikasi/dibatalkan.")
            return

        catatan = self.txtVerifCatatan.toPlainText().strip()
        if not catatan:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Tuliskan alasan penolakan pada Catatan Petugas!")
            return

        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi Penolakan",
            f"Tolak pengajuan {self.pengajuan_terpilih['kode_pengajuan']}?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.pengajuan_model.tolak_pengajuan(
                    self.pengajuan_terpilih["id_pengajuan"],
                    self.id_petugas,
                    catatan,
                )
                QtWidgets.QMessageBox.information(self, "Berhasil", "Pengajuan pinjaman telah ditolak.")
                self._reset_panel_verifikasi()
                self.muat_tabel_pengajuan()
            except Exception as exc:
                QtWidgets.QMessageBox.critical(self, "Error", f"Gagal menolak pengajuan:\n{exc}")
