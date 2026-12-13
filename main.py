import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

UI_DIR = os.path.join(BASE_DIR, "ui")
if UI_DIR not in sys.path:
    sys.path.insert(0, UI_DIR)

from PyQt5 import QtWidgets

from controller.dashboard_admin import HalamanAdmin
from controller.dashboard_anggota import HalamanAnggota
from controller.dashboard_petugas import HalamanPetugas
from model.User import User
from ui.login import Ui_LoginWindow

#Form login utama untuk semua peran
class HalamanLogin(QtWidgets.QWidget, Ui_LoginWindow):

    #Inisialisasi form login
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        self.chkShowPassword.toggled.connect(self.toggle_password)
        self.btnReset.clicked.connect(self.keluar_sistem)

    #Tampilkan atau sembunyikan password
    def toggle_password(self, checked):
        mode = QtWidgets.QLineEdit.Normal if checked else QtWidgets.QLineEdit.Password
        self.txtPassword.setEchoMode(mode)

    #Keluar langsung dari aplikasi
    def keluar_sistem(self):
        QtWidgets.QApplication.quit()


class AppController:
    """Pengatur alur navigasi antar window Login dan Dashboard sesuai role."""

    #Inisialisasi aplikasi utama
    def __init__(self):
        self.app = QtWidgets.QApplication(sys.argv)
        self.app.setStyleSheet(
            "QMessageBox { font-size: 15px; } "
            "QMessageBox QLabel { font-size: 15px; color: #1E2D2B; } "
            "QMessageBox QPushButton { font-size: 14px; min-width: 80px; padding: 6px 16px; }"
        )
        self.login = None
        self.window = None

    #Jalankan event loop aplikasi
    def run(self):
        self.show_login()
        sys.exit(self.app.exec_())

    #Tampilkan halaman login
    def show_login(self):
        self.login = HalamanLogin()
        self.login.btnLogin.clicked.connect(self.proses_login)
        self.login.txtPassword.returnPressed.connect(self.proses_login)
        self.login.txtUsername.returnPressed.connect(self.login.txtPassword.setFocus)
        self.login.show()

    #Validasi kredensial dan buka dashboard sesuai role
    def proses_login(self):
        username = self.login.txtUsername.text().strip()
        password = self.login.txtPassword.text()

        if not username or not password:
            self.login.lblError.setText("Username dan password wajib diisi!")
            QtWidgets.QMessageBox.warning(self.login, "Error", "Isi semua field!")
            return

        try:
            user = User()
            user_data = user.login(username, password)
        except Exception as exc:
            self.login.lblError.setText("Gagal terhubung ke database.")
            QtWidgets.QMessageBox.critical(
                self.login,
                "Koneksi Database Gagal",
                f"Pastikan MySQL/MariaDB aktif dan database 'koperasi_simpan_pinjam' sudah diimpor.\n\nDetail: {exc}",
            )
            return

        if not user_data:
            self.login.lblError.setText("Username atau password salah!")
            QtWidgets.QMessageBox.warning(self.login, "Login Gagal", "Username atau password salah!")
            return

        if user_data.get("status") != "aktif":
            self.login.lblError.setText("Akun Anda berstatus nonaktif.")
            QtWidgets.QMessageBox.warning(
                self.login, "Akun Nonaktif", "Akun Anda berstatus nonaktif. Hubungi Admin atau Petugas."
            )
            return

        role = str(user_data.get("role", "")).strip().lower()
        try:
            if role == "admin":
                self.window = HalamanAdmin(user_data)
            elif role == "petugas":
                self.window = HalamanPetugas(user_data)
            elif role == "anggota":
                self.window = HalamanAnggota(user_data)
            else:
                self.login.lblError.setText("Role pengguna tidak dikenali.")
                QtWidgets.QMessageBox.warning(self.login, "Error", "Role pengguna tidak valid!")
                return
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self.login, "Error", f"Gagal membuka halaman utama:\n{exc}")
            return

        self.window.show()
        self.login.close()
        self.window.sinyal_logout.connect(self.show_login)


if __name__ == "__main__":
    controller = AppController()
    controller.run()
