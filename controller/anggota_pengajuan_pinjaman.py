from PyQt5 import QtCore, QtWidgets

from controller.dialog_batal_pengajuan import DialogBatalPengajuan
from controller.dialog_detail_pengajuan import DialogDetailPengajuan
from controller.dialog_simulasi_angsuran import DialogSimulasiAngsuran
from controller.dialog_tambah_pengajuan import DialogTambahPengajuan
from controller.dialog_ubah_pengajuan import DialogUbahPengajuan
from controller.ui_helper import terapkan_warna_status
from model.connectiondb import format_rupiah, format_tanggal


#Controller menu Pengajuan Pinjaman pada halaman Anggota.
class AnggotaPengajuanPinjamanMixin:

    # Inisialisasi pencarian, filter status, tabel, dan tombol aksi pengajuan pinjaman
    #Hubungkan seluruh kontrol halaman Pengajuan Pinjaman Anggota.
    def _init_anggota_pengajuan_pinjaman(self):
        self.btnRefreshPengajuan.clicked.connect(self.muat_ulang_pengajuan)
        self.txtCariPengajuan.textChanged.connect(lambda _t: self.muat_tabel_pengajuan())
        self.txtCariPengajuan.returnPressed.connect(self.muat_tabel_pengajuan)
        self.cmbFilterStatusPengajuan.currentIndexChanged.connect(lambda _i: self.muat_tabel_pengajuan())
        self.btnBukaSimulasi.clicked.connect(self.buka_simulasi)
        self.btnTambahPengajuan.clicked.connect(lambda: self.buka_tambah_pengajuan())
        self.tblPengajuan.itemSelectionChanged.connect(self.pilih_pengajuan)
        self.btnDetailPengajuan.clicked.connect(self.buka_detail_pengajuan)
        self.btnUbahPengajuan.clicked.connect(self.buka_ubah_pengajuan)
        self.btnBatalkanPengajuan.clicked.connect(self.buka_batal_pengajuan)

    # Mengembalikan pencarian dan filter status pengajuan ke default lalu memuat ulang tabel
    #Reset kolom pencarian & filter status pengajuan ke awal lalu muat ulang tabel.
    def muat_ulang_pengajuan(self):
        self.txtCariPengajuan.blockSignals(True)
        self.cmbFilterStatusPengajuan.blockSignals(True)
        self.txtCariPengajuan.clear()
        self.cmbFilterStatusPengajuan.setCurrentIndex(0)
        self.txtCariPengajuan.blockSignals(False)
        self.cmbFilterStatusPengajuan.blockSignals(False)
        self.muat_tabel_pengajuan()

    # Memuat daftar pengajuan pinjaman milik anggota ke tabel
    #Ambil daftar pengajuan milik anggota sesuai filter dan tampilkan di tabel.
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
                catatan = r.get("catatan_petugas")
                if not catatan and r.get("status") == "dibatalkan":
                    catatan = r.get("alasan_batal")
                vals = [
                    str(r["kode_pengajuan"]),
                    format_tanggal(r["tanggal_pengajuan"]),
                    str(r["nama_parameter"]),
                    format_rupiah(r["jumlah"]),
                    f"{int(r['tenor'])} bln",
                    format_rupiah(r["est_angsuran"]),
                    str(r["status"]).capitalize(),
                    str(r.get("keperluan") or "-"),
                    str(catatan or "-"),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, r)
                    elif col in (3, 5):
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col == 6:
                        terapkan_warna_status(item, text)
                    self.tblPengajuan.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat data pengajuan:\n{exc}")

    # Mengosongkan panel ringkasan pengajuan terpilih
    #Bersihkan seluruh field ringkasan pengajuan di sisi kanan halaman.
    def _kosongkan_info_pengajuan(self):
        self.pengajuan_terpilih = None
        self.txtInfoPengajuanId.clear()
        self.txtInfoJenisPinjaman.clear()
        self.txtInfoJumlah.clear()
        self.txtInfoTenorBunga.clear()
        self.txtInfoEstAngsuran.clear()
        self.txtInfoStatus.clear()
        self.txtInfoKeperluan.clear()
        self.txtInfoCatatan.clear()

    # Menampilkan ringkasan pengajuan pinjaman yang sedang dipilih di tabel
    #Salin data baris pengajuan terpilih ke panel ringkasan sebelah kanan.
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
        self.txtInfoKeperluan.setText(str(data.get("keperluan") or "-"))

        catatan = data.get("catatan_petugas")
        if not catatan and data.get("status") == "dibatalkan":
            catatan = data.get("alasan_batal")
        self.txtInfoCatatan.setPlainText(str(catatan or ""))

    # Menjalankan dialog pengajuan yang dapat berpindah ke simulasi tanpa menumpuk jendela
    def _jalankan_dialog_dengan_simulasi(self, buat_dialog, prefill=None):
        while True:
            dialog = buat_dialog(prefill)
            hasil = dialog.exec_()
            if dialog.simulasi_diminta:
                prefill = dict(dialog.draft_prefill or {})
                sim_dialog = DialogSimulasiAngsuran(prefill=prefill)
                if sim_dialog.exec_() == QtWidgets.QDialog.Accepted and sim_dialog.data_ajukan:
                    prefill.update(sim_dialog.data_ajukan)
                continue
            return hasil == QtWidgets.QDialog.Accepted

    # Membuka dialog pengajuan pinjaman baru
    #Tampilkan form ajukan pinjaman baru dan segarkan data jika tersimpan.
    def buka_tambah_pengajuan(self, prefill=None):
        if self._jalankan_dialog_dengan_simulasi(
            lambda p: DialogTambahPengajuan(self.id_anggota, prefill=p),
            prefill=prefill,
        ):
            self.muat_tabel_pengajuan()
            self.muat_dashboard()

    # Membuka dialog detail pengajuan pinjaman terpilih
    #Tampilkan rincian lengkap dan hasil verifikasi pengajuan terpilih.
    def buka_detail_pengajuan(self):
        if not self.pengajuan_terpilih:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih pengajuan di tabel terlebih dahulu!")
            return
        dialog = DialogDetailPengajuan(self.pengajuan_terpilih)
        dialog.exec_()

    # Membuka dialog ubah pengajuan pinjaman (khusus status Menunggu)
    #Validasi status Menunggu lalu buka dialog ubah pengajuan terpilih.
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
        if self._jalankan_dialog_dengan_simulasi(
            lambda p: DialogUbahPengajuan(self.pengajuan_terpilih, prefill=p),
        ):
            self.muat_tabel_pengajuan()

    # Membuka dialog pembatalan pengajuan pinjaman (khusus status Menunggu)
    #Validasi status Menunggu lalu buka dialog konfirmasi pembatalan pengajuan.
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
