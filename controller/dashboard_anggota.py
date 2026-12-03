from PyQt5 import QtCore, QtWidgets

from controller.dialog_anggota import (
    DialogBatalPengajuan,
    DialogDetailPengajuan,
    DialogProfilAnggota,
    DialogSimulasiAngsuran,
    DialogTambahPengajuan,
    DialogUbahPengajuan,
)
from controller.ui_helper import tampilkan_pesan_detail
from model.Anggota import Anggota
from model.Angsuran import Angsuran
from model.PengajuanPinjaman import PengajuanPinjaman
from model.Pinjaman import Pinjaman
from model.TransaksiSimpanan import TransaksiSimpanan
from model.connectiondb import format_rupiah, format_tanggal
from ui.anggota_main import Ui_AnggotaMainWindow


class HalamanAnggota(QtWidgets.QMainWindow, Ui_AnggotaMainWindow):
    """Controller halaman utama Anggota (Dashboard, Pengajuan, Riwayat, Jadwal Angsuran)."""

    sinyal_logout = QtCore.pyqtSignal()

    def __init__(self, user_data):
        super().__init__()
        self.setupUi(self)
        self.user_data = user_data

        self.anggota_model = Anggota()
        self.pengajuan_model = PengajuanPinjaman()
        self.pinjaman_model = Pinjaman()
        self.simpanan_model = TransaksiSimpanan()
        self.angsuran_model = Angsuran()

        self.anggota_data = self.anggota_model.get_by_user_id(user_data["id_user"])
        if not self.anggota_data:
            raise ValueError("Profil anggota untuk akun ini belum terdaftar.")

        self.id_anggota = int(self.anggota_data["id_anggota"])
        self.pengajuan_terpilih = None

        self.lblUserInfo.setText(f"Login sebagai: {self.anggota_data['nama_lengkap']} (Anggota)")

        # Navigasi sidebar
        halaman_map = [
            (self.btnNavDashboard, 0, "Dashboard & Informasi Keuangan Anggota"),
            (self.btnNavPengajuan, 1, "Pengajuan Pinjaman"),
            (self.btnNavTransaksi, 2, "Riwayat Transaksi"),
            (self.btnNavAngsuran, 3, "Jadwal Angsuran"),
        ]
        for btn, idx, judul in halaman_map:
            btn.clicked.connect(lambda _c, i=idx, j=judul: self.pindah_halaman(i, j))
        self.btnLogout.clicked.connect(self.kembali)

        # Page 0: Dashboard
        self.btnProfilAnggota.clicked.connect(self.buka_profil)
        self.btnSimulasiCepat.clicked.connect(self.buka_simulasi)
        self.btnRefreshDashboard.clicked.connect(self.muat_dashboard)
        self.btnDashLihatSemuaAngsuran.clicked.connect(self.ke_halaman_angsuran)
        self.btnDashLihatSemuaTransaksi.clicked.connect(self.ke_halaman_transaksi)

        # Page 1: Pengajuan Pinjaman
        self.btnRefreshPengajuan.clicked.connect(self.muat_tabel_pengajuan)
        self.txtCariPengajuan.returnPressed.connect(self.muat_tabel_pengajuan)
        self.cmbFilterStatusPengajuan.currentIndexChanged.connect(lambda _i: self.muat_tabel_pengajuan())
        self.btnBukaSimulasi.clicked.connect(self.buka_simulasi)
        self.btnTambahPengajuan.clicked.connect(lambda: self.buka_tambah_pengajuan())
        self.tblPengajuan.itemSelectionChanged.connect(self.pilih_pengajuan)
        self.btnDetailPengajuan.clicked.connect(self.buka_detail_pengajuan)
        self.btnUbahPengajuan.clicked.connect(self.buka_ubah_pengajuan)
        self.btnBatalkanPengajuan.clicked.connect(self.buka_batal_pengajuan)

        # Page 2: Riwayat Transaksi
        tahun_ini = QtCore.QDate.currentDate().year()
        self.dtTransDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dtTransSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        self.btnFilterTransaksi.clicked.connect(self.muat_riwayat_transaksi)
        self.txtCariTransaksi.returnPressed.connect(self.muat_riwayat_transaksi)
        self.cmbJenisTransaksi.currentIndexChanged.connect(lambda _i: self.muat_riwayat_transaksi())
        self.btnResetTransaksi.clicked.connect(self.reset_filter_transaksi)
        self.btnDetailTransaksi.clicked.connect(self.lihat_detail_transaksi)

        # Page 3: Jadwal Angsuran
        self.cmbPilihPinjaman.currentIndexChanged.connect(lambda _i: self.muat_jadwal_angsuran())
        self.cmbStatusAngsuran.currentIndexChanged.connect(lambda _i: self.muat_jadwal_angsuran())
        self.btnRefreshAngsuran.clicked.connect(self.muat_halaman_angsuran)
        self.btnDetailAngsuran.clicked.connect(self.lihat_detail_angsuran)

        self.pindah_halaman(0, "Dashboard & Informasi Keuangan Anggota")

    def pindah_halaman(self, idx, judul):
        self.stackedAnggota.setCurrentIndex(idx)
        self.lblPageTitle.setText(judul)
        if idx == 0:
            self.muat_dashboard()
        elif idx == 1:
            self.muat_tabel_pengajuan()
        elif idx == 2:
            self.muat_riwayat_transaksi()
        elif idx == 3:
            self.muat_halaman_angsuran()

    def ke_halaman_transaksi(self):
        self.btnNavTransaksi.setChecked(True)
        self.pindah_halaman(2, "Riwayat Transaksi")

    def ke_halaman_angsuran(self):
        self.btnNavAngsuran.setChecked(True)
        self.pindah_halaman(3, "Jadwal Angsuran")

    # ------------------------------------------------------------------
    # Page 0: Dashboard
    # ------------------------------------------------------------------
    def muat_dashboard(self):
        try:
            self.anggota_data = self.anggota_model.get_by_user_id(self.user_data["id_user"])
            a = self.anggota_data
            self.lblWelcomeNama.setText(f"Selamat Datang, {a['nama_lengkap']}")
            self.lblWelcomeMeta.setText(
                f"ID Anggota: {a['kode_anggota']}  •  Status: {str(a['status']).capitalize()}  •  "
                f"Bergabung sejak: {format_tanggal(a['tgl_bergabung'])}"
            )

            pokok = float(a["saldo_pokok"] or 0)
            wajib = float(a["saldo_wajib"] or 0)
            sukarela = float(a["saldo_sukarela"] or 0)
            total = float(a["saldo_total"] or 0)

            kewajiban = self.pinjaman_model.get_ringkasan_kewajiban(self.id_anggota)
            sisa_pinjaman = float(kewajiban["sisa_angsuran"] or 0) + float(kewajiban["denda_berjalan"] or 0)

            self.lblValTotalSimpanan.setText(format_rupiah(total))
            self.lblValPokokWajib.setText(format_rupiah(pokok + wajib))
            self.lblValSukarela.setText(format_rupiah(sukarela))
            self.lblValSisaPinjaman.setText(format_rupiah(sisa_pinjaman))

            # Tabel angsuran terdekat
            angsuran_rows = self.angsuran_model.get_angsuran_berikutnya(self.id_anggota, limit=6)
            self.tblDashAngsuran.setRowCount(0)
            for r in angsuran_rows:
                row = self.tblDashAngsuran.rowCount()
                self.tblDashAngsuran.insertRow(row)
                vals = [
                    str(r["kode_pinjaman"]),
                    str(r["angsuran_ke"]),
                    format_tanggal(r["tgl_jatuh_tempo"]),
                    format_rupiah(r["nominal_total"]),
                    str(r["status"]).replace("_", " ").title(),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 1:
                        item.setTextAlignment(QtCore.Qt.AlignCenter)
                    elif col == 3:
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblDashAngsuran.setItem(row, col, item)

            # Tabel transaksi terakhir
            trx_rows = self.simpanan_model.get_riwayat_anggota(self.id_anggota, limit=6)
            self.tblDashTransaksi.setRowCount(0)
            for r in trx_rows:
                row = self.tblDashTransaksi.rowCount()
                self.tblDashTransaksi.insertRow(row)
                vals = [
                    format_tanggal(r["tanggal"]),
                    str(r["kode"]),
                    str(r["jenis_transaksi"]),
                    format_rupiah(r["nominal"]),
                    str(r["keterangan"] or "-"),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 3:
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblDashTransaksi.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat dashboard anggota:\n{exc}")

    def buka_profil(self):
        self.anggota_data = self.anggota_model.get_by_user_id(self.user_data["id_user"])
        dialog = DialogProfilAnggota(self.anggota_data)
        dialog.exec_()

    def buka_simulasi(self):
        dialog = DialogSimulasiAngsuran()
        if dialog.exec_() == QtWidgets.QDialog.Accepted and dialog.data_ajukan:
            self.buka_tambah_pengajuan(prefill=dialog.data_ajukan)

    # ------------------------------------------------------------------
    # Page 1: Pengajuan Pinjaman
    # ------------------------------------------------------------------
    def muat_tabel_pengajuan(self):
        try:
            keyword = self.txtCariPengajuan.text()
            status = self.cmbFilterStatusPengajuan.currentText()
            rows = self.pengajuan_model.select_data_tabel(status, keyword, id_anggota=self.id_anggota)

            self.tblPengajuan.setRowCount(0)
            self._kosongkan_info_pengajuan()
            for r in rows:
                row = self.tblPengajuan.rowCount()
                self.tblPengajuan.insertRow(row)
                vals = [
                    str(r["kode_pengajuan"]),
                    format_tanggal(r["tanggal_pengajuan"]),
                    str(r["nama_parameter"]),
                    format_rupiah(r["jumlah"]),
                    f"{int(r['tenor'])} bln",
                    format_rupiah(r["est_angsuran"]),
                    str(r["status"]).capitalize(),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, r)
                    elif col in (3, 5):
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblPengajuan.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat data pengajuan:\n{exc}")

    def _kosongkan_info_pengajuan(self):
        self.pengajuan_terpilih = None
        self.txtInfoPengajuanId.clear()
        self.txtInfoJenisPinjaman.clear()
        self.txtInfoJumlah.clear()
        self.txtInfoTenorBunga.clear()
        self.txtInfoEstAngsuran.clear()
        self.txtInfoStatus.clear()
        self.txtInfoCatatan.clear()

    def pilih_pengajuan(self):
        row = self.tblPengajuan.currentRow()
        if row < 0:
            return
        data = self.tblPengajuan.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        self.pengajuan_terpilih = data
        self.txtInfoPengajuanId.setText(str(data["kode_pengajuan"]))
        self.txtInfoJenisPinjaman.setText(str(data["nama_parameter"]))
        self.txtInfoJumlah.setText(format_rupiah(data["jumlah"]))
        self.txtInfoTenorBunga.setText(f"{int(data['tenor'])} bulan • {float(data['suku_bunga']):.2f}%")
        self.txtInfoEstAngsuran.setText(format_rupiah(data["est_angsuran"]))
        self.txtInfoStatus.setText(str(data["status"]).capitalize())

        catatan = data.get("catatan_petugas")
        if not catatan and data.get("status") == "dibatalkan":
            catatan = data.get("alasan_batal")
        self.txtInfoCatatan.setPlainText(str(catatan or ""))

    def buka_tambah_pengajuan(self, prefill=None):
        dialog = DialogTambahPengajuan(self.id_anggota, prefill=prefill)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.muat_tabel_pengajuan()
            self.muat_dashboard()

    def buka_detail_pengajuan(self):
        if not self.pengajuan_terpilih:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih pengajuan di tabel terlebih dahulu!")
            return
        dialog = DialogDetailPengajuan(self.pengajuan_terpilih)
        dialog.exec_()

    def buka_ubah_pengajuan(self):
        if not self.pengajuan_terpilih:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih pengajuan di tabel terlebih dahulu!")
            return
        if self.pengajuan_terpilih["status"] != "menunggu":
            QtWidgets.QMessageBox.warning(
                self,
                "Tidak Dapat Diubah",
                "Hanya pengajuan dengan status Menunggu yang dapat diubah.",
            )
            return
        dialog = DialogUbahPengajuan(self.pengajuan_terpilih)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.muat_tabel_pengajuan()

    def buka_batal_pengajuan(self):
        if not self.pengajuan_terpilih:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih pengajuan di tabel terlebih dahulu!")
            return
        if self.pengajuan_terpilih["status"] != "menunggu":
            QtWidgets.QMessageBox.warning(
                self,
                "Tidak Dapat Dibatalkan",
                "Hanya pengajuan dengan status Menunggu yang dapat dibatalkan.",
            )
            return
        dialog = DialogBatalPengajuan(self.pengajuan_terpilih)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.muat_tabel_pengajuan()
            self.muat_dashboard()

    # ------------------------------------------------------------------
    # Page 2: Riwayat Transaksi
    # ------------------------------------------------------------------
    def reset_filter_transaksi(self):
        tahun_ini = QtCore.QDate.currentDate().year()
        self.txtCariTransaksi.clear()
        self.cmbJenisTransaksi.setCurrentIndex(0)
        self.dtTransDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dtTransSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        self.muat_riwayat_transaksi()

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
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblRiwayatTransaksi.setItem(row, col, item)

            self.lblTotalBarisTransaksi.setText(f"Menampilkan {len(rows)} transaksi")
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat riwayat transaksi:\n{exc}")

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

    # ------------------------------------------------------------------
    # Page 3: Jadwal Angsuran
    # ------------------------------------------------------------------
    def muat_halaman_angsuran(self):
        try:
            selected_id = self.cmbPilihPinjaman.currentData()
            self.cmbPilihPinjaman.blockSignals(True)
            self.cmbPilihPinjaman.clear()
            self.cmbPilihPinjaman.addItem("Semua Pinjaman", None)

            pinjaman_list = self.pinjaman_model.get_pinjaman_anggota(self.id_anggota)
            idx_restore = 0
            for idx, p in enumerate(pinjaman_list, start=1):
                label = f"{p['kode_pinjaman']} ({format_rupiah(p['jumlah_pinjaman'])}) - {str(p['status']).capitalize()}"
                self.cmbPilihPinjaman.addItem(label, p["id_pinjaman"])
                if selected_id is not None and int(p["id_pinjaman"]) == int(selected_id):
                    idx_restore = idx
            self.cmbPilihPinjaman.setCurrentIndex(idx_restore)
            self.cmbPilihPinjaman.blockSignals(False)

            self.muat_jadwal_angsuran()
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat daftar pinjaman:\n{exc}")

    def muat_jadwal_angsuran(self):
        try:
            id_pinjaman = self.cmbPilihPinjaman.currentData()
            status = self.cmbStatusAngsuran.currentText()

            kewajiban = self.pinjaman_model.get_ringkasan_kewajiban(self.id_anggota, id_pinjaman=id_pinjaman)
            sisa_plus_denda = float(kewajiban["sisa_angsuran"] or 0) + float(kewajiban["denda_berjalan"] or 0)
            self.lblValTotalKewajiban.setText(format_rupiah(kewajiban["total_kewajiban"]))
            self.lblValSudahDibayar.setText(format_rupiah(kewajiban["sudah_dibayar"]))
            self.lblValSisaTagihan.setText(format_rupiah(sisa_plus_denda))

            rows = self.angsuran_model.select_data_tabel(
                status=status, keyword="", id_anggota=self.id_anggota, id_pinjaman=id_pinjaman
            )
            self.tblJadwalAngsuran.setRowCount(0)
            for r in rows:
                row = self.tblJadwalAngsuran.rowCount()
                self.tblJadwalAngsuran.insertRow(row)

                if r["total_bayar"] is not None:
                    total_tagihan = float(r["total_bayar"])
                else:
                    total_tagihan = float(r["nominal_pokok"]) + float(r["nominal_bunga"]) + float(r["nominal_denda"])

                vals = [
                    str(r["kode_pinjaman"]),
                    str(r["angsuran_ke"]),
                    format_tanggal(r["tgl_jatuh_tempo"]),
                    format_rupiah(r["nominal_pokok"]),
                    format_rupiah(r["nominal_bunga"]),
                    format_rupiah(r["nominal_denda"]),
                    format_rupiah(total_tagihan),
                    format_tanggal(r["tanggal_bayar"]),
                    str(r["status"]).replace("_", " ").title(),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, r)
                    elif col == 1:
                        item.setTextAlignment(QtCore.Qt.AlignCenter)
                    elif col in (3, 4, 5, 6):
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblJadwalAngsuran.setItem(row, col, item)

            self.lblTotalBarisAngsuran.setText(f"{len(rows)} jadwal angsuran")
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat jadwal angsuran:\n{exc}")

    def lihat_detail_angsuran(self):
        row = self.tblJadwalAngsuran.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih baris angsuran pada tabel terlebih dahulu!")
            return
        r = self.tblJadwalAngsuran.item(row, 0).data(QtCore.Qt.UserRole)
        if not r:
            return
        total_tagihan = (
            float(r["total_bayar"])
            if r["total_bayar"] is not None
            else float(r["nominal_pokok"]) + float(r["nominal_bunga"]) + float(r["nominal_denda"])
        )
        rows = [
            ("Kode Angsuran", r["kode_angsuran"]),
            ("ID Pinjaman", r["kode_pinjaman"]),
            ("Angsuran Ke-", r["angsuran_ke"]),
            ("Jatuh Tempo", format_tanggal(r["tgl_jatuh_tempo"])),
            ("Pokok", format_rupiah(r["nominal_pokok"])),
            ("Bunga", format_rupiah(r["nominal_bunga"])),
            ("Hari Terlambat", f"{r['hari_terlambat']} hari"),
            ("Denda", format_rupiah(r["nominal_denda"])),
            ("Total Tagihan", format_rupiah(total_tagihan)),
            ("Tanggal Bayar", format_tanggal(r["tanggal_bayar"])),
            ("Status", str(r["status"]).replace("_", " ").title()),
        ]
        tampilkan_pesan_detail(self, "Detail Angsuran & Denda", rows)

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
