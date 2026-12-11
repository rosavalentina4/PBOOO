from PyQt5 import QtWidgets

from model.PengajuanPinjaman import PengajuanPinjaman
from model.connectiondb import format_rupiah
from ui.ag_dialog_batal_pengajuan import Ui_DialogBatalPengajuan


#Dialog konfirmasi pembatalan pengajuan pinjaman.
class DialogBatalPengajuan(QtWidgets.QDialog, Ui_DialogBatalPengajuan):

    # Inisialisasi dialog konfirmasi pembatalan pengajuan pinjaman
    #Tampilkan informasi pengajuan yang akan dibatalkan dan hubungkan tombol aksi.
    def __init__(self, pengajuan_data):
        super().__init__()
        self.setupUi(self)
        self.pengajuan_data = pengajuan_data
        self.pengajuan_model = PengajuanPinjaman()

        self.txtBatalId.setText(str(pengajuan_data.get("kode_pengajuan", "-")))
        self.txtBatalJumlah.setText(format_rupiah(pengajuan_data.get("jumlah")))

        self.btnKembaliBatal.clicked.connect(self.reject)
        self.btnKonfirmasiBatal.clicked.connect(self.konfirmasi_batal)

    # Memproses pembatalan pengajuan pinjaman di database
    #Batalkan pengajuan pinjaman beserta alasan pembatalan dari anggota.
    def konfirmasi_batal(self):
        alasan = self.txtBatalAlasan.toPlainText().strip()
        try:
            self.pengajuan_model.batalkan_data(self.pengajuan_data["id_pengajuan"], alasan)
            QtWidgets.QMessageBox.information(self, "Berhasil", "Pengajuan pinjaman telah dibatalkan.")
            self.accept()
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal membatalkan pengajuan:\n{exc}")
