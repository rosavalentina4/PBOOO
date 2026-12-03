from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import tampilkan_pesan_detail
from model.Anggota import Anggota
from model.Angsuran import Angsuran
from model.PengajuanPinjaman import PengajuanPinjaman
from model.Pinjaman import Pinjaman
from model.TransaksiSimpanan import TransaksiSimpanan
from model.connectiondb import format_rupiah, format_tanggal
from ui.petugas_main import Ui_PetugasMainWindow


KATEGORI_MAP = {
    "Simpanan Wajib": "wajib",
    "Simpanan Sukarela": "sukarela",
    "Simpanan Pokok": "pokok",
}


class HalamanPetugas(QtWidgets.QMainWindow, Ui_PetugasMainWindow):
    """Controller halaman utama Petugas (Dashboard, Anggota, Verifikasi, Simpanan, Angsuran)."""

    sinyal_logout = QtCore.pyqtSignal()

    def __init__(self, user_data):
        super().__init__()
        self.setupUi(self)
        self.user_data = user_data
        self.id_petugas = int(user_data["id_user"])

        self.anggota_model = Anggota()
        self.pengajuan_model = PengajuanPinjaman()
        self.pinjaman_model = Pinjaman()
        self.simpanan_model = TransaksiSimpanan()
        self.angsuran_model = Angsuran()

        self.anggota_simpanan_terpilih = None
        self.pengajuan_terpilih = None
        self.angsuran_terpilih = None

        self.lblUserInfo.setText(f"Login sebagai: {user_data['nama_lengkap']} (Petugas)")

        # Navigasi sidebar
        halaman_map = [
            (self.btnNavDashboard, 0, "Dashboard Petugas"),
            (self.btnNavAnggota, 1, "Kelola Data Anggota"),
            (self.btnNavVerifikasi, 2, "Verifikasi Pengajuan Pinjaman"),
            (self.btnNavSimpanan, 3, "Transaksi Simpanan"),
            (self.btnNavAngsuran, 4, "Kelola Angsuran"),
        ]
        for btn, idx, judul in halaman_map:
            btn.clicked.connect(lambda _c, i=idx, j=judul: self.pindah_halaman(i, j))
        self.btnLogout.clicked.connect(self.kembali)

        # Page 0: Dashboard
        self.btnRefreshDashboard.clicked.connect(self.muat_dashboard)

        # Page 1: Data Anggota
        self.btnRefreshAnggota.clicked.connect(self.muat_tabel_anggota)
        self.txtCariAnggota.returnPressed.connect(self.muat_tabel_anggota)
        self.cmbFilterStatusAnggota.currentIndexChanged.connect(lambda _i: self.muat_tabel_anggota())
        self.tblAnggota.itemSelectionChanged.connect(self.pilih_anggota)
        self.btnTambahAnggota.clicked.connect(self.tambah_anggota)
        self.btnEditAnggota.clicked.connect(self.ubah_anggota)
        self.btnHapusAnggota.clicked.connect(self.hapus_anggota)
        self.btnResetAnggota.clicked.connect(self.reset_form_anggota)

        # Page 2: Verifikasi Pinjaman
        self.dateMulaiAngsuran.setDate(QtCore.QDate.currentDate().addMonths(1))
        self.btnRefreshPengajuan.clicked.connect(self.muat_tabel_pengajuan)
        self.txtCariPengajuan.returnPressed.connect(self.muat_tabel_pengajuan)
        self.cmbFilterStatusPengajuan.currentIndexChanged.connect(lambda _i: self.muat_tabel_pengajuan())
        self.tblPengajuan.itemSelectionChanged.connect(self.pilih_pengajuan)
        self.btnLihatDataAnggota.clicked.connect(self.cek_data_anggota_pengajuan)
        self.btnSetujuiPinjaman.clicked.connect(self.setujui_pengajuan)
        self.btnTolakPinjaman.clicked.connect(self.tolak_pengajuan)

        # Page 3: Transaksi Simpanan
        self.btnFilterSimpanan.clicked.connect(self.muat_tabel_simpanan)
        self.txtCariSimpanan.returnPressed.connect(self.muat_tabel_simpanan)
        self.cmbFilterJenisSimpanan.currentIndexChanged.connect(lambda _i: self.muat_tabel_simpanan())
        self.btnCekSaldoAnggota.clicked.connect(self.cek_saldo_anggota)
        self.btnSimpanTransaksiSimpanan.clicked.connect(self.simpan_transaksi_simpanan)
        self.btnResetSimpanan.clicked.connect(self.reset_form_simpanan)

        # Page 4: Kelola Angsuran
        self.dateBayarAngsuran.setDate(QtCore.QDate.currentDate())
        self.btnRefreshAngsuran.clicked.connect(self.muat_tabel_angsuran)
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

        self.pindah_halaman(0, "Dashboard Petugas")

    def pindah_halaman(self, idx, judul):
        self.stackedWidget.setCurrentIndex(idx)
        self.lblPageTitle.setText(judul)
        if idx == 0:
            self.muat_dashboard()
        elif idx == 1:
            self.muat_tabel_anggota()
        elif idx == 2:
            self.muat_tabel_pengajuan()
        elif idx == 3:
            self.muat_tabel_simpanan()
        elif idx == 4:
            self.muat_tabel_angsuran()

    # ------------------------------------------------------------------
    # Page 0: Dashboard
    # ------------------------------------------------------------------
    def muat_dashboard(self):
        try:
            data = self.pinjaman_model.get_dashboard_petugas()
            self.lblTotalAnggota.setText(str(data["total_anggota"]))
            self.lblPengajuanPending.setText(str(data["pengajuan_pending"]))
            self.lblSimpananHariIni.setText(format_rupiah(data["simpanan_hari_ini"]))
            self.lblAngsuranJatuhTempo.setText(str(data["angsuran_jatuh_tempo"]))

            self.tblDashboardPetugas.setRowCount(0)
            for r in data["ringkasan"]:
                row = self.tblDashboardPetugas.rowCount()
                self.tblDashboardPetugas.insertRow(row)
                vals = [
                    format_tanggal(r["tanggal"]),
                    str(r["jenis"]),
                    str(r["kode_anggota"]),
                    str(r["nama"]),
                    format_rupiah(r["nominal"]),
                    str(r["status"]),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 4:
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblDashboardPetugas.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat dashboard:\n{exc}")

    # ------------------------------------------------------------------
    # Page 1: Data Anggota
    # ------------------------------------------------------------------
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
                    format_rupiah(r["saldo_total"]),
                    str(r["status"]).capitalize(),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, r)
                    elif col == 4:
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblAnggota.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat data anggota:\n{exc}")

    def pilih_anggota(self):
        row = self.tblAnggota.currentRow()
        if row < 0:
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
        self.spnSimpananPokok.setValue(float(data.get("saldo_pokok") or 0))
        self.spnSimpananPokok.setEnabled(False)
        self.cmbAnggotaStatus.setCurrentText(str(data["status"]).capitalize())

    def reset_form_anggota(self):
        self.txtAnggotaId.clear()
        self.txtAnggotaNik.clear()
        self.txtAnggotaNama.clear()
        self.txtAnggotaHp.clear()
        self.txtAnggotaAlamat.clear()
        self.txtAnggotaUsername.clear()
        self.txtAnggotaPassword.clear()
        self.txtAnggotaPassword.setPlaceholderText("Password awal akun")
        self.spnSimpananPokok.setValue(0)
        self.spnSimpananPokok.setEnabled(True)
        self.cmbAnggotaStatus.setCurrentIndex(0)
        self.tblAnggota.clearSelection()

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

    def tambah_anggota(self):
        nik = self.txtAnggotaNik.text().strip()
        nama = self.txtAnggotaNama.text().strip()
        hp = self.txtAnggotaHp.text().strip()
        alamat = self.txtAnggotaAlamat.toPlainText().strip()
        username = self.txtAnggotaUsername.text().strip()
        password = self.txtAnggotaPassword.text()
        pokok = self.spnSimpananPokok.value()
        status = self.cmbAnggotaStatus.currentText()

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

    def hapus_anggota(self):
        id_anggota = self._id_anggota_terpilih()
        if not id_anggota:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih anggota pada tabel terlebih dahulu!")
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

    # ------------------------------------------------------------------
    # Page 2: Verifikasi Pengajuan Pinjaman
    # ------------------------------------------------------------------
    def muat_tabel_pengajuan(self):
        try:
            keyword = self.txtCariPengajuan.text()
            status = self.cmbFilterStatusPengajuan.currentText()
            rows = self.pengajuan_model.select_data_tabel(status, keyword)

            self.tblPengajuan.setRowCount(0)
            self.pengajuan_terpilih = None
            for r in rows:
                row = self.tblPengajuan.rowCount()
                self.tblPengajuan.insertRow(row)
                vals = [
                    str(r["kode_pengajuan"]),
                    format_tanggal(r["tanggal_pengajuan"]),
                    f"{r['kode_anggota']} - {r['nama_anggota']}",
                    format_rupiah(r["jumlah"]),
                    f"{int(r['tenor'])} bln",
                    str(r["status"]).capitalize(),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, r)
                    elif col == 3:
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblPengajuan.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat data pengajuan:\n{exc}")

    def pilih_pengajuan(self):
        row = self.tblPengajuan.currentRow()
        if row < 0:
            return
        data = self.tblPengajuan.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        self.pengajuan_terpilih = data
        self.txtVerifIdPengajuan.setText(str(data["kode_pengajuan"]))
        self.txtVerifAnggota.setText(f"{data['kode_anggota']} - {data['nama_anggota']}")
        self.txtVerifNominal.setText(format_rupiah(data["jumlah"]))
        self.txtVerifTenor.setText(f"{int(data['tenor'])} bulan • {float(data['suku_bunga']):.2f}%")
        self.txtVerifAngsuranEst.setText(format_rupiah(data["est_angsuran"]))
        self.txtVerifKeperluan.setPlainText(str(data["keperluan"] or ""))
        self.txtVerifCatatan.setPlainText(str(data["catatan_petugas"] or ""))
        if data.get("tanggal_mulai_angsuran"):
            self.dateMulaiAngsuran.setDate(self._to_qdate(data["tanggal_mulai_angsuran"]))
        else:
            self.dateMulaiAngsuran.setDate(QtCore.QDate.currentDate().addMonths(1))

    def _reset_panel_verifikasi(self):
        self.pengajuan_terpilih = None
        self.txtVerifIdPengajuan.clear()
        self.txtVerifAnggota.clear()
        self.txtVerifNominal.clear()
        self.txtVerifTenor.clear()
        self.txtVerifAngsuranEst.clear()
        self.txtVerifKeperluan.clear()
        self.txtVerifCatatan.clear()
        self.dateMulaiAngsuran.setDate(QtCore.QDate.currentDate().addMonths(1))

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

    # ------------------------------------------------------------------
    # Page 3: Transaksi Simpanan
    # ------------------------------------------------------------------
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
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblTransaksiSimpanan.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat transaksi simpanan:\n{exc}")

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

    # ------------------------------------------------------------------
    # Page 4: Kelola Angsuran
    # ------------------------------------------------------------------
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
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblAngsuran.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat data angsuran:\n{exc}")

    def _to_qdate(self, tgl):
        """Konversi date/datetime/string YYYY-MM-DD menjadi QDate."""
        if hasattr(tgl, "year"):
            return QtCore.QDate(tgl.year, tgl.month, tgl.day)
        q = QtCore.QDate.fromString(str(tgl).split(" ")[0], "yyyy-MM-dd")
        return q if q.isValid() else QtCore.QDate.currentDate()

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
        self.cmbStatusAngsuran.setCurrentText(str(data["status"]).replace("_", " ").title())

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

    def perbarui_total_bayar(self):
        pokok_bunga = self.spnNominalPokokBunga.value()
        denda = self.spnNominalDenda.value() if self.chkBayarDenda.isChecked() else 0.0
        self.txtTotalBayarAngsuran.setText(format_rupiah(pokok_bunga + denda))

    def _ambil_tarif_denda_aktif(self):
        """Ambil tarif denda (%) dari angsuran terpilih atau ID Pinjaman yang diinput."""
        if self.angsuran_terpilih and self.angsuran_terpilih.get("tarif_denda") is not None:
            return float(self.angsuran_terpilih.get("tarif_denda") or 0)
        pinj = self.angsuran_model.get_tarif_denda_by_pinjaman(self.txtAngsuranIdPinjaman.text())
        if pinj:
            self.txtAngsuranNamaAnggota.setText(str(pinj["nama_anggota"]))
            return float(pinj["tarif_denda"] or 0)
        return None

    def hitung_otomatis_denda(self):
        """Hitung hari terlambat dan denda otomatis saat tanggal bayar berubah."""
        if self.angsuran_terpilih and self.angsuran_terpilih.get("tgl_jatuh_tempo"):
            q_jt = self._to_qdate(self.angsuran_terpilih["tgl_jatuh_tempo"])
            hari = max(0, q_jt.daysTo(self.dateBayarAngsuran.date()))
            self.spnHariTerlambat.blockSignals(True)
            self.spnHariTerlambat.setValue(hari)
            self.spnHariTerlambat.blockSignals(False)
        self._perbarui_denda_dari_hari()

    def _perbarui_denda_dari_hari(self):
        """Perbarui nominal denda, checkbox denda, status, dan total bayar otomatis."""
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

        if self.cmbStatusAngsuran.currentText() != "Lunas":
            self.cmbStatusAngsuran.setCurrentText("Terlambat" if denda > 0 else "Belum Lunas")

        self.perbarui_total_bayar()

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
        self.cmbStatusAngsuran.setCurrentIndex(0)
        self.chkBayarDenda.setChecked(False)
        self.tblAngsuran.clearSelection()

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
        status = self.cmbStatusAngsuran.currentText()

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

    def kembali(self):
        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            "Yakin ingin logout?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            self.close()
            self.sinyal_logout.emit()
