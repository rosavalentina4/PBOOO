from PyQt5 import QtWidgets

from model.connectiondb import format_rupiah, format_tanggal
from ui.ag_dialog_detail_pengajuan import Ui_DialogDetailPengajuan


#Dialog detail pengajuan & hasil verifikasi.
class DialogDetailPengajuan(QtWidgets.QDialog, Ui_DialogDetailPengajuan):

    # Inisialisasi dialog detail pengajuan pinjaman beserta catatan verifikasi
    #Tampilkan seluruh informasi rincian pengajuan pinjaman ke field read-only.
    def __init__(self, pengajuan_data):
        super().__init__()
        self.setupUi(self)
        self.txtDetId.setText(str(pengajuan_data.get("kode_pengajuan", "-")))
        self.txtDetTanggal.setText(format_tanggal(pengajuan_data.get("tanggal_pengajuan")))
        self.txtDetJenis.setText(str(pengajuan_data.get("nama_parameter", "-")))
        self.txtDetJumlah.setText(format_rupiah(pengajuan_data.get("jumlah")))
        self.txtDetTenorBunga.setText(
            f"{pengajuan_data.get('tenor', 0)} bulan • {float(pengajuan_data.get('suku_bunga') or 0):.2f}% / bln"
        )
        self.txtDetAngsuran.setText(format_rupiah(pengajuan_data.get("est_angsuran")))
        self.txtDetKeperluan.setPlainText(str(pengajuan_data.get("keperluan") or "-"))

        status = str(pengajuan_data.get("status") or "-").capitalize()
        self.txtDetStatus.setText(status)
        self.txtDetTglVerif.setText(format_tanggal(pengajuan_data.get("tanggal_verifikasi")))

        catatan = pengajuan_data.get("catatan_petugas")
        if not catatan and pengajuan_data.get("status") == "dibatalkan":
            catatan = pengajuan_data.get("alasan_batal")
        self.txtDetCatatan.setPlainText(str(catatan or "-"))

        self.btnTutupDetailPengajuan.clicked.connect(self.accept)
