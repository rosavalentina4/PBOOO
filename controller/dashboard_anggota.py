from PyQt5 import QtCore, QtWidgets

from controller.anggota_dashboard import AnggotaDashboardMixin
from controller.anggota_jadwal_angsuran import AnggotaJadwalAngsuranMixin
from controller.anggota_pengajuan_pinjaman import AnggotaPengajuanPinjamanMixin
from controller.anggota_riwayat_transaksi import AnggotaRiwayatTransaksiMixin
from controller.anggota_simpanan_wajib import AnggotaSimpananWajibMixin
from model.Anggota import Anggota
from model.Angsuran import Angsuran
from model.PengajuanPinjaman import PengajuanPinjaman
from model.Pinjaman import Pinjaman
from model.TransaksiSimpanan import TransaksiSimpanan
from ui.anggota_main import Ui_AnggotaMainWindow


#Controller utama halaman Anggota yang menggabungkan seluruh menu peran Anggota.
class HalamanAnggota(
    QtWidgets.QMainWindow,
    Ui_AnggotaMainWindow,
    AnggotaDashboardMixin,
    AnggotaPengajuanPinjamanMixin,
    AnggotaRiwayatTransaksiMixin,
    AnggotaJadwalAngsuranMixin,
    AnggotaSimpananWajibMixin,
):

    sinyal_logout = QtCore.pyqtSignal()

    # Inisialisasi halaman utama Anggota beserta profil anggota, model, dan tiap menu sidebar
    #Siapkan UI Anggota, validasi profil anggota, navigasi sidebar, dan tiap menu.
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
            (self.btnNavSimpananWajib, 4, "Jadwal Simpanan Wajib"),
        ]
        for btn, idx, judul in halaman_map:
            btn.clicked.connect(lambda _c, i=idx, j=judul: self.pindah_halaman(i, j))
        self.btnLogout.clicked.connect(self.kembali)

        # Inisialisasi masing-masing menu Anggota
        self._init_anggota_dashboard()
        self._init_anggota_pengajuan_pinjaman()
        self._init_anggota_riwayat_transaksi()
        self._init_anggota_jadwal_angsuran()
        self._init_anggota_simpanan_wajib()

        self.pindah_halaman(0, "Dashboard & Informasi Keuangan Anggota")

    # Berpindah ke halaman menu Anggota tertentu dan memuat ulang datanya
    #Aktifkan halaman stackedAnggota sesuai indeks menu dan muat data halaman.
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
        elif idx == 4:
            self.muat_jadwal_simpanan_wajib()

    # Konfirmasi logout dan kembali ke halaman login
    #Tampilkan konfirmasi logout lalu tutup jendela Anggota dan pancarkan sinyal_logout.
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
