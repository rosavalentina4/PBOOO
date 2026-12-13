from PyQt5 import QtWidgets

from controller.dialog_anggota_helper import (
    hitung_simulasi_pinjaman,
    isi_combo_parameter,
)
from model.PengajuanPinjaman import PengajuanPinjaman
from model.connectiondb import format_rupiah, format_tanggal
from ui.ag_dialog_ubah_pengajuan import Ui_DialogUbahPengajuan


#Dialog ubah pengajuan pinjaman (khusus status menunggu).
class DialogUbahPengajuan(QtWidgets.QDialog, Ui_DialogUbahPengajuan):

    # Inisialisasi form dialog ubah pengajuan dengan data pengajuan yang dipilih
    #Muat data pengajuan ke form ubah dan hubungkan seluruh event kontrol.
    def __init__(self, pengajuan_data, prefill=None):
        super().__init__()
        self.setupUi(self)
        self.pengajuan_data = pengajuan_data
        self.pengajuan_model = PengajuanPinjaman()
        self.simulasi_diminta = False
        self.draft_prefill = None

        self.txtUbahId.setText(str(pengajuan_data.get("kode_pengajuan", "")))
        self.txtUbahTanggal.setText(format_tanggal(pengajuan_data.get("tanggal_pengajuan")))
        prefill_param_id = (
            prefill.get("id_parameter", pengajuan_data.get("id_parameter"))
            if prefill
            else pengajuan_data.get("id_parameter")
        )
        isi_combo_parameter(self.cmbUbahJenis, selected_id=prefill_param_id)
        param_awal = self.cmbUbahJenis.currentData()
        if param_awal:
            self.spnUbahTenor.setMaximum(int(param_awal["tenor_maks"]))

        jumlah_awal = (
            prefill["jumlah"]
            if prefill and "jumlah" in prefill
            else (pengajuan_data.get("jumlah") or 100000)
        )
        tenor_awal = (
            prefill["tenor"]
            if prefill and "tenor" in prefill
            else (pengajuan_data.get("tenor") or 1)
        )
        keperluan_awal = (
            prefill["keperluan"]
            if prefill and "keperluan" in prefill
            else (pengajuan_data.get("keperluan") or "")
        )

        self.spnUbahJumlah.setValue(float(jumlah_awal))
        self.spnUbahTenor.setValue(int(tenor_awal))
        self.txtUbahKeperluan.setPlainText(str(keperluan_awal))

        self.cmbUbahJenis.currentIndexChanged.connect(self._on_jenis_berubah)
        self.spnUbahJumlah.valueChanged.connect(lambda _v: self.hitung_simulasi())
        self.spnUbahTenor.valueChanged.connect(lambda _v: self.hitung_simulasi())
        self.btnHitungUlangPengajuan.clicked.connect(self.buka_simulasi_angsuran)
        self.btnBatalUbah.clicked.connect(self.reject)
        self.btnSimpanUbah.clicked.connect(self.simpan_perubahan)

        self._on_jenis_berubah()

    # Membuka dialog simulasi angsuran lengkap dari form ubah pengajuan
    #Tutup sementara dialog ubah pengajuan agar tidak bertumpuk, lalu minta buka Simulasi Angsuran.
    def buka_simulasi_angsuran(self):
        param = self.cmbUbahJenis.currentData()
        self.draft_prefill = {
            "id_parameter": param["id_parameter"] if param else None,
            "jumlah": self.spnUbahJumlah.value(),
            "tenor": self.spnUbahTenor.value(),
            "keperluan": self.txtUbahKeperluan.toPlainText(),
        }
        self.simulasi_diminta = True
        self.reject()

    # Memperbarui suku bunga dan tenor maksimal saat jenis pinjaman diubah
    #Perbarui tampilan bunga dan batas tenor maksimal sesuai parameter terpilih.
    def _on_jenis_berubah(self):
        param = self.cmbUbahJenis.currentData()
        if param:
            self.txtUbahBunga.setText(f"{float(param['suku_bunga']):.2f} %")
            self.spnUbahTenor.setMaximum(int(param["tenor_maks"]))
        self.hitung_simulasi()

    # Menghitung ulang estimasi angsuran bulanan dan total pengembalian
    #Hitung estimasi angsuran dan total kembali lalu tampilkan ke form ubah.
    def hitung_simulasi(self):
        param = self.cmbUbahJenis.currentData()
        bunga = float(param["suku_bunga"]) if param else float(self.pengajuan_data.get("suku_bunga") or 0)
        jumlah = self.spnUbahJumlah.value()
        tenor = self.spnUbahTenor.value()
        angsuran_bln, _tb, total_bayar, _jadwal = hitung_simulasi_pinjaman(jumlah, bunga, tenor)
        self.txtUbahEstAngsuran.setText(format_rupiah(angsuran_bln))
        self.txtUbahEstTotal.setText(format_rupiah(total_bayar))
        return bunga, angsuran_bln, total_bayar

    # Menyimpan perubahan pengajuan pinjaman ke database
    #Validasi input dan perbarui data pengajuan pinjaman yang masih berstatus Menunggu.
    def simpan_perubahan(self):
        param = self.cmbUbahJenis.currentData()
        if not param:
            QtWidgets.QMessageBox.warning(self, "Error", "Pilih jenis pinjaman!")
            return

        keperluan = self.txtUbahKeperluan.toPlainText().strip()
        if not keperluan:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Keperluan pinjaman tidak boleh kosong!")
            return

        bunga, angsuran_bln, total_bayar = self.hitung_simulasi()
        try:
            self.pengajuan_model.update_data(
                self.pengajuan_data["id_pengajuan"],
                param["id_parameter"],
                self.spnUbahJumlah.value(),
                self.spnUbahTenor.value(),
                bunga,
                angsuran_bln,
                total_bayar,
                keperluan,
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Perubahan pengajuan berhasil disimpan.")
            self.accept()
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal mengubah pengajuan:\n{exc}")
