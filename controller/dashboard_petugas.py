from PyQt5 import QtCore, QtWidgets

from controller.petugas_dashboard import PetugasDashboardMixin
from controller.petugas_data_anggota import PetugasDataAnggotaMixin
from controller.petugas_kelola_angsuran import PetugasKelolaAngsuranMixin
from controller.petugas_transaksi_simpanan import PetugasTransaksiSimpananMixin
from controller.petugas_verifikasi_pinjaman import PetugasVerifikasiPinjamanMixin
from model.Anggota import Anggota
from model.Angsuran import Angsuran
from model.ParameterSimpanan import ParameterSimpanan
from model.PengajuanPinjaman import PengajuanPinjaman
from model.Pinjaman import Pinjaman
from model.TransaksiSimpanan import TransaksiSimpanan
from ui.petugas_main import Ui_PetugasMainWindow


#Controller utama halaman Petugas yang menggabungkan seluruh menu peran Petugas.
class HalamanPetugas(
    QtWidgets.QMainWindow,
    Ui_PetugasMainWindow,
    PetugasDashboardMixin,
    PetugasDataAnggotaMixin,
    PetugasVerifikasiPinjamanMixin,
    PetugasTransaksiSimpananMixin,
    PetugasKelolaAngsuranMixin,
):

    sinyal_logout = QtCore.pyqtSignal()

    # Inisialisasi halaman utama Petugas beserta model dan setiap menu sidebar
    #Siapkan UI Petugas, inisialisasi model, navigasi sidebar, dan tiap menu.
    def __init__(self, user_data):
        super().__init__()
        self.setupUi(self)
        self.user_data = user_data
        self.id_petugas = int(user_data["id_user"])

        self.anggota_model = Anggota()
        self.pengajuan_model = PengajuanPinjaman()
        self.pinjaman_model = Pinjaman()
        self.simpanan_model = TransaksiSimpanan()
        self.param_simpanan_model = ParameterSimpanan()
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

        # Inisialisasi masing-masing menu Petugas
        self._init_petugas_dashboard()
        self._init_petugas_data_anggota()
        self._init_petugas_verifikasi_pinjaman()
        self._init_petugas_transaksi_simpanan()
        self._init_petugas_kelola_angsuran()

        self.pindah_halaman(0, "Dashboard Petugas")

    # Mengonversi nilai tanggal (date/datetime/string) menjadi objek QDate
    #Konversi date/datetime/string YYYY-MM-DD menjadi QDate.
    def _to_qdate(self, tgl):
        if hasattr(tgl, "year"):
            return QtCore.QDate(tgl.year, tgl.month, tgl.day)
        q = QtCore.QDate.fromString(str(tgl).split(" ")[0], "yyyy-MM-dd")
        return q if q.isValid() else QtCore.QDate.currentDate()

    # Berpindah ke halaman menu Petugas tertentu dan memuat ulang datanya
    #Aktifkan halaman stackedWidget sesuai indeks menu dan muat data halaman.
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
            self.muat_dropdown_kategori_simpanan()
            self.muat_dropdown_anggota_simpanan()
            self.muat_tabel_simpanan()
        elif idx == 4:
            self.muat_tabel_angsuran()

    # Konfirmasi logout dan kembali ke halaman login
    #Tampilkan konfirmasi logout lalu tutup jendela Petugas dan pancarkan sinyal_logout.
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
