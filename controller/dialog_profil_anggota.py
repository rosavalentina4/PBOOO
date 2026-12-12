import os

from PyQt5 import QtGui, QtWidgets

from model.User import User
from ui.ag_dialog_profil_anggota import Ui_DialogProfilAnggota


#Dialog profil anggota dan ubah password.
class DialogProfilAnggota(QtWidgets.QDialog, Ui_DialogProfilAnggota):

    # Inisialisasi dialog profil anggota dan pengaturan field password
    #Tampilkan data profil anggota dan hubungkan tombol simpan password.
    def __init__(self, anggota_data):
        super().__init__()
        self.setupUi(self)
        self.anggota_data = anggota_data
        self.user_model = User()

        self.txtPassLama.setEchoMode(QtWidgets.QLineEdit.Password)
        self.txtPassBaru.setEchoMode(QtWidgets.QLineEdit.Password)
        self.txtPassKonfirmasi.setEchoMode(QtWidgets.QLineEdit.Password)

        img_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images"))
        self._icon_eye_open = QtGui.QIcon(os.path.join(img_dir, "icon_eye_open.png"))
        self._icon_eye_closed = QtGui.QIcon(os.path.join(img_dir, "icon_eye_closed.png"))
        for field in (self.txtPassLama, self.txtPassBaru, self.txtPassKonfirmasi):
            act = field.addAction(self._icon_eye_closed, QtWidgets.QLineEdit.TrailingPosition)
            act.setCheckable(True)
            act.setToolTip("Tampilkan / sembunyikan password")
            act.toggled.connect(lambda checked, f=field, a=act: self._toggle_password_field(f, a, checked))

        self.txtProfilId.setText(str(anggota_data.get("kode_anggota", "-")))
        self.txtProfilNama.setText(str(anggota_data.get("nama_lengkap", "-")))
        self.txtProfilNik.setText(str(anggota_data.get("nik", "-")))
        self.txtProfilTelp.setText(str(anggota_data.get("no_hp", "-")))
        self.txtProfilAlamat.setPlainText(str(anggota_data.get("alamat") or "-"))
        self.txtProfilStatus.setText(str(anggota_data.get("status", "-")).capitalize())

        self.btnTutupProfil.clicked.connect(self.reject)
        self.btnSimpanPassword.clicked.connect(self.simpan_password)

    # Menampilkan atau menyembunyikan teks pada field password profil anggota
    #Ubah echo mode field password dan ikon mata sesuai status toggle.
    def _toggle_password_field(self, field, action, checked):
        if checked:
            field.setEchoMode(QtWidgets.QLineEdit.Normal)
            action.setIcon(self._icon_eye_open)
        else:
            field.setEchoMode(QtWidgets.QLineEdit.Password)
            action.setIcon(self._icon_eye_closed)

    # Memvalidasi password lama dan menyimpan password baru anggota
    #Validasi kecocokan dan panjang password baru lalu perbarui di database.
    def simpan_password(self):
        lama = self.txtPassLama.text()
        baru = self.txtPassBaru.text()
        konf = self.txtPassKonfirmasi.text()

        if not lama or not baru or not konf:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Lengkapi semua field password!")
            return
        if len(baru) < 4:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Password baru minimal 4 karakter.")
            return
        if baru != konf:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Konfirmasi password baru tidak cocok!")
            return

        try:
            self.user_model.ubah_password(self.anggota_data["id_user"], lama, baru)
            QtWidgets.QMessageBox.information(self, "Berhasil", "Password berhasil diubah.")
            self.txtPassLama.clear()
            self.txtPassBaru.clear()
            self.txtPassKonfirmasi.clear()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))
