from PyQt5 import QtCore, QtWidgets

from controller.admin_bunga_denda import AdminBungaDendaMixin
from controller.admin_dashboard import AdminDashboardMixin
from controller.admin_kelola_simpanan import AdminKelolaSimpananMixin
from controller.admin_kelola_user import AdminKelolaUserMixin
from controller.admin_laporan import AdminLaporanMixin
from controller.admin_transaksi_simpanan import AdminTransaksiSimpananMixin
from model.ParameterPinjaman import ParameterPinjaman
from model.ParameterSimpanan import ParameterSimpanan
from model.Pinjaman import Pinjaman
from model.TransaksiSimpanan import TransaksiSimpanan
from model.User import User
from ui.admin_main import Ui_AdminMainWindow


#Controller utama halaman Admin yang menggabungkan seluruh menu peran Admin.
class HalamanAdmin(
    QtWidgets.QMainWindow,
    Ui_AdminMainWindow,
    AdminDashboardMixin,
    AdminKelolaUserMixin,
    AdminKelolaSimpananMixin,
    AdminBungaDendaMixin,
    AdminLaporanMixin,
    AdminTransaksiSimpananMixin,
):

    sinyal_logout = QtCore.pyqtSignal()

    # Inisialisasi halaman utama Admin beserta model dan setiap menu sidebar
    #Siapkan UI Admin, inisialisasi model, navigasi sidebar, dan tiap menu.
    def __init__(self, user_data):
        super().__init__()
        self.setupUi(self)
        self.user_data = user_data

        self.user_model = User()
        self.param_model = ParameterPinjaman()
        self.param_simpanan_model = ParameterSimpanan()
        self.pinjaman_model = Pinjaman()
        self.simpanan_model = TransaksiSimpanan()

        self.lblUserInfo.setText(f"Login sebagai: {user_data['nama_lengkap']} (Admin)")

        # Navigasi sidebar
        halaman_map = [
            (self.btnNavDashboard, 0, "Dashboard Admin"),
            (self.btnNavUser, 1, "Kelola User"),
            (self.btnNavKelolaSimpanan, 5, "Kelola Parameter Simpanan"),
            (self.btnNavParameter, 2, "Kelola Parameter Bunga & Denda"),
            (self.btnNavLaporan, 3, "Laporan Keuangan"),
            (self.btnNavTransaksi, 4, "Transaksi Simpanan"),
        ]
        for btn, idx, judul in halaman_map:
            btn.clicked.connect(lambda _c, i=idx, j=judul: self.pindah_halaman(i, j))

        self.btnLogout.clicked.connect(self.kembali)

        # Inisialisasi masing-masing menu Admin
        self._init_admin_dashboard()
        self._init_admin_kelola_user()
        self._init_admin_kelola_simpanan()
        self._init_admin_bunga_denda()
        self._init_admin_laporan()
        self._init_admin_transaksi_simpanan()

        # Muat data awal
        self.pindah_halaman(0, "Dashboard Admin")

    # Berpindah ke halaman menu Admin tertentu dan memuat ulang datanya
    #Aktifkan halaman stackedWidget sesuai indeks menu dan muat data halaman.
    def pindah_halaman(self, idx, judul):
        self.stackedWidget.setCurrentIndex(idx)
        self.lblPageTitle.setText(judul)
        if idx == 0:
            self.muat_dashboard()
        elif idx == 1:
            self.muat_tabel_user()
        elif idx == 2:
            self.muat_tabel_parameter()
        elif idx == 3:
            self.muat_laporan()
        elif idx == 4:
            self.muat_dropdown_kategori_admin()
            self.muat_tabel_transaksi()
        elif idx == 5:
            self.muat_tabel_param_simpanan()

    # Konfirmasi logout dan kembali ke halaman login
    #Tampilkan konfirmasi logout lalu tutup jendela Admin dan pancarkan sinyal_logout.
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
