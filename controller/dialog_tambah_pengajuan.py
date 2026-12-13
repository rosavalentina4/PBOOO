from PyQt5 import QtCore, QtWidgets

from controller.dialog_anggota_helper import (
    hitung_simulasi_pinjaman,
    isi_combo_parameter,
)
from model.PengajuanPinjaman import PengajuanPinjaman
from model.connectiondb import format_rupiah
from ui.ag_dialog_tambah_pengajuan import Ui_DialogTambahPengajuan


#Dialog pengajuan pinjaman baru oleh anggota.
class DialogTambahPengajuan(QtWidgets.QDialog, Ui_DialogTambahPengajuan):

    # Inisialisasi form dialog pengajuan pinjaman baru beserta nilai awal
    def __init__(self, id_anggota, prefill=None):
        super().__init__()
        self.setupUi(self)
        self.id_anggota = int(id_anggota)
        self.pengajuan_model = PengajuanPinjaman()
        self.simulasi_diminta = False
        self.draft_prefill = None

        self.dtTambahTanggal.setDate(QtCore.QDate.currentDate())
        prefill_param_id = prefill.get("id_parameter") if prefill else None
        isi_combo_parameter(self.cmbTambahJenis, selected_id=prefill_param_id)
        param_awal = self.cmbTambahJenis.currentData()
        if param_awal:
            self.spnTambahTenor.setMaximum(int(param_awal["tenor_maks"]))

        if prefill:
            if "tanggal" in prefill and isinstance(prefill["tanggal"], QtCore.QDate):
                self.dtTambahTanggal.setDate(prefill["tanggal"])
            if "jumlah" in prefill:
                self.spnTambahJumlah.setValue(float(prefill["jumlah"]))
            if "tenor" in prefill:
                self.spnTambahTenor.setValue(int(prefill["tenor"]))
            if "keperluan" in prefill:
                self.txtTambahKeperluan.setPlainText(str(prefill["keperluan"]))

        self.cmbTambahJenis.currentIndexChanged.connect(self._on_jenis_berubah)
        self.spnTambahJumlah.valueChanged.connect(lambda _v: self.hitung_simulasi())
        self.spnTambahTenor.valueChanged.connect(lambda _v: self.hitung_simulasi())
        self.btnHitungSimulasiTambah.clicked.connect(self.buka_simulasi_angsuran)
        self.btnBatalTambah.clicked.connect(self.reject)
        self.btnKirimPengajuan.clicked.connect(self.kirim_pengajuan)

        self._on_jenis_berubah()

    # Membuka dialog simulasi angsuran lengkap dari form tambah pengajuan
    def buka_simulasi_angsuran(self):
        param = self.cmbTambahJenis.currentData()
        self.draft_prefill = {
            "id_parameter": param["id_parameter"] if param else None,
            "jumlah": self.spnTambahJumlah.value(),
            "tenor": self.spnTambahTenor.value(),
            "tanggal": self.dtTambahTanggal.date(),
            "keperluan": self.txtTambahKeperluan.toPlainText(),
        }
        self.simulasi_diminta = True
        self.reject()

    # Memperbarui suku bunga dan batas tenor maksimal saat jenis pinjaman berubah
    def _on_jenis_berubah(self):
        param = self.cmbTambahJenis.currentData()
        if param:
            self.txtTambahBunga.setText(f"{float(param['suku_bunga']):.2f} %")
            self.spnTambahTenor.setMaximum(int(param["tenor_maks"]))
        else:
            self.txtTambahBunga.setText("0.00 %")
        self.hitung_simulasi()

    # Menghitung estimasi angsuran per bulan dan total pengembalian
    def hitung_simulasi(self):
        param = self.cmbTambahJenis.currentData()
        bunga = float(param["suku_bunga"]) if param else 0.0
        jumlah = self.spnTambahJumlah.value()
        if jumlah <= 0 or jumlah < 100000 or jumlah > 100000000:
            QtWidgets.QMessageBox.warning(
                self,
                "Validasi",
                "Jumlah pengajuan pinjaman minimal Rp 100.000 dan maksimal Rp 100.000.000!",
            )
            return

        tenor = self.spnTambahTenor.value()
        angsuran_bln, _tb, total_bayar, _jadwal = hitung_simulasi_pinjaman(jumlah, bunga, tenor)
        self.txtTambahEstAngsuran.setText(format_rupiah(angsuran_bln))
        self.txtTambahEstTotal.setText(format_rupiah(total_bayar))
        return bunga, angsuran_bln, total_bayar

    # Memvalidasi dan menyimpan pengajuan pinjaman baru ke database
    def kirim_pengajuan(self):
        param = self.cmbTambahJenis.currentData()
        if not param:
            QtWidgets.QMessageBox.warning(self, "Error", "Belum ada jenis pinjaman aktif.")
            return

        keperluan = self.txtTambahKeperluan.toPlainText().strip()
        if not keperluan:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Keperluan pinjaman tidak boleh kosong!")
            return

        jumlah = self.spnTambahJumlah.value()
        if jumlah <= 0 or jumlah < 100000 or jumlah > 100000000:
            QtWidgets.QMessageBox.warning(
                self,
                "Validasi",
                "Jumlah pengajuan pinjaman minimal Rp 100.000 dan maksimal Rp 100.000.000!",
            )
            return

        tenor = self.spnTambahTenor.value()
        if tenor > int(param["tenor_maks"]):
            QtWidgets.QMessageBox.warning(
                self,
                "Validasi",
                f"Tenor maksimal untuk {param['nama_parameter']} adalah {param['tenor_maks']} bulan.",
            )
            return

        bunga, angsuran_bln, total_bayar = self.hitung_simulasi()
        tgl = self.dtTambahTanggal.date().toString("yyyy-MM-dd")

        try:
            self.pengajuan_model.insert_data(
                self.id_anggota,
                param["id_parameter"],
                tgl,
                jumlah,
                tenor,
                bunga,
                angsuran_bln,
                total_bayar,
                keperluan,
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Pengajuan pinjaman berhasil dikirim.")
            self.accept()
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal mengirim pengajuan:\n{exc}")
