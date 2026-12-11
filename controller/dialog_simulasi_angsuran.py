from PyQt5 import QtCore, QtWidgets

from controller.dialog_anggota_helper import hitung_simulasi_pinjaman, isi_combo_parameter
from model.connectiondb import format_rupiah
from ui.ag_dialog_simulasi_angsuran import Ui_DialogSimulasiAngsuran


#Dialog kalkulator simulasi angsuran pinjaman.
class DialogSimulasiAngsuran(QtWidgets.QDialog, Ui_DialogSimulasiAngsuran):

    # Inisialisasi dialog simulasi angsuran beserta nilai prefill opsional
    #Siapkan combo jenis pinjaman, nilai awal nominal/tenor, dan event tombol.
    def __init__(self, prefill=None):
        super().__init__()
        self.setupUi(self)
        self.data_ajukan = None

        prefill_param_id = prefill.get("id_parameter") if prefill else None
        isi_combo_parameter(self.cmbSimJenis, selected_id=prefill_param_id)
        param_awal = self.cmbSimJenis.currentData()
        if param_awal:
            self.spnSimBunga.setValue(float(param_awal["suku_bunga"]))
            self.spnSimTenor.setMaximum(int(param_awal["tenor_maks"]))

        if prefill:
            if "jumlah" in prefill:
                self.spnSimNominal.setValue(float(prefill["jumlah"]))
            if "tenor" in prefill:
                self.spnSimTenor.setValue(int(prefill["tenor"]))

        self.cmbSimJenis.currentIndexChanged.connect(self._on_jenis_berubah)
        self.btnHitungSimulasi.clicked.connect(self.hitung)
        self.btnResetSimulasi.clicked.connect(self.reset_simulasi)
        self.btnTutupSimulasi.clicked.connect(self.reject)
        self.btnAjukanDariSimulasi.clicked.connect(self.ajukan_dari_simulasi)

        self._on_jenis_berubah()

    # Menyinkronkan suku bunga dan batas tenor maksimal saat jenis pinjaman berubah
    #Perbarui suku bunga, batas tenor maksimal, dan hitung ulang simulasi.
    def _on_jenis_berubah(self):
        param = self.cmbSimJenis.currentData()
        if param:
            self.spnSimBunga.setValue(float(param["suku_bunga"]))
            self.spnSimTenor.setMaximum(int(param["tenor_maks"]))
        self.hitung()

    # Menghitung dan menampilkan rincian tabel simulasi angsuran per bulan
    #Hitung angsuran bulanan, total bunga, total bayar, dan isi tabel jadwal simulasi.
    def hitung(self):
        param = self.cmbSimJenis.currentData()
        bunga = float(param["suku_bunga"]) if param else self.spnSimBunga.value()
        self.spnSimBunga.setValue(bunga)
        jumlah = self.spnSimNominal.value()
        tenor = self.spnSimTenor.value()
        angsuran_bln, total_bunga, total_bayar, jadwal = hitung_simulasi_pinjaman(jumlah, bunga, tenor)

        self.lblValSimAngsuran.setText(format_rupiah(angsuran_bln))
        self.lblValSimTotalBunga.setText(format_rupiah(total_bunga))
        self.lblValSimTotalBayar.setText(format_rupiah(total_bayar))

        self.tblSimulasiAngsuran.setRowCount(0)
        for bln, pokok, bng, total, sisa in jadwal:
            row = self.tblSimulasiAngsuran.rowCount()
            self.tblSimulasiAngsuran.insertRow(row)
            vals = [
                str(bln),
                format_rupiah(pokok),
                format_rupiah(bng),
                format_rupiah(total),
                format_rupiah(sisa),
            ]
            for col, text in enumerate(vals):
                item = QtWidgets.QTableWidgetItem(text)
                if col > 0:
                    item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                else:
                    item.setTextAlignment(QtCore.Qt.AlignCenter)
                self.tblSimulasiAngsuran.setItem(row, col, item)

    # Mengembalikan parameter simulasi ke nilai default awal
    #Reset jenis, nominal, dan tenor simulasi ke nilai standar lalu hitung ulang.
    def reset_simulasi(self):
        if self.cmbSimJenis.count() > 0:
            self.cmbSimJenis.setCurrentIndex(0)
        self.spnSimNominal.setValue(5000000.0)
        self.spnSimTenor.setValue(12)
        self._on_jenis_berubah()

    # Mengirimkan hasil parameter simulasi ke form pengajuan pinjaman
    #Simpan parameter simulasi terpilih ke data_ajukan lalu tutup dialog sebagai Accepted.
    def ajukan_dari_simulasi(self):
        param = self.cmbSimJenis.currentData()
        self.data_ajukan = {
            "id_parameter": param["id_parameter"] if param else None,
            "jumlah": self.spnSimNominal.value(),
            "tenor": self.spnSimTenor.value(),
        }
        self.accept()
