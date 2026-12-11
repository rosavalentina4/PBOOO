from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import terapkan_warna_status
from model.connectiondb import format_rupiah, format_tanggal


#Controller menu Dashboard pada halaman Petugas.
class PetugasDashboardMixin:

    # Inisialisasi event dan tombol Muat Ulang pada Dashboard Petugas
    #Hubungkan tombol Muat Ulang pada halaman Dashboard Petugas.
    def _init_petugas_dashboard(self):
        self.btnRefreshDashboard.clicked.connect(self.muat_dashboard)

    # Memuat statistik kartu dan ringkasan aktivitas operasional terbaru
    #Ambil ringkasan operasional koperasi dan tampilkan pada Dashboard Petugas.
    def muat_dashboard(self):
        try:
            data = self.pinjaman_model.get_dashboard_petugas()
            self.lblTotalAnggota.setText(str(data["total_anggota"]))
            self.lblPengajuanPending.setText(str(data["pengajuan_pending"]))
            self.lblSimpananHariIni.setText(format_rupiah(data["simpanan_hari_ini"]))
            self.lblAngsuranJatuhTempo.setText(str(data["angsuran_jatuh_tempo"]))

            self.tblDashboardPetugas.setRowCount(0)
            for r in data["ringkasan"]:
                row = self.tblDashboardPetugas.rowCount()
                self.tblDashboardPetugas.insertRow(row)
                vals = [
                    format_tanggal(r["tanggal"]),
                    str(r["jenis"]),
                    str(r["kode_anggota"]),
                    str(r["nama"]),
                    format_rupiah(r["nominal"]),
                    str(r["status"]),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 4:
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col == 5:
                        terapkan_warna_status(item, text)
                    self.tblDashboardPetugas.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat dashboard:\n{exc}")
