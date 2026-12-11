from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import terapkan_warna_status
from model.connectiondb import format_rupiah, format_tanggal


#Controller menu Dashboard pada halaman Admin.
class AdminDashboardMixin:

    # Inisialisasi event dan tombol pada menu Dashboard Admin
    #Hubungkan tombol Muat Ulang pada halaman Dashboard Admin.
    def _init_admin_dashboard(self):
        self.btnRefreshDashboard.clicked.connect(self.muat_dashboard)

    # Memuat data statistik kartu dan tabel ringkasan aktivitas terbaru
    #Ambil ringkasan statistik koperasi dan tampilkan ke tabel Dashboard Admin.
    def muat_dashboard(self):
        try:
            data = self.pinjaman_model.get_dashboard_admin()
            self.lblTotalAnggota.setText(str(data["total_anggota"]))
            self.lblTotalSimpanan.setText(format_rupiah(data["total_simpanan"]))
            self.lblTotalPinjaman.setText(format_rupiah(data["total_pinjaman"]))
            self.lblTotalAngsuran.setText(format_rupiah(data["total_angsuran"]))

            self.tblDashboardRingkasan.setRowCount(0)
            for row_data in data["ringkasan"]:
                row = self.tblDashboardRingkasan.rowCount()
                self.tblDashboardRingkasan.insertRow(row)
                vals = [
                    format_tanggal(row_data["tanggal"]),
                    str(row_data["id_transaksi"]),
                    str(row_data["kategori"]),
                    str(row_data["nama"]),
                    format_rupiah(row_data["nominal"]),
                    str(row_data["ket"]),
                    str(row_data["status"]).replace("_", " ").title(),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 4:
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col == 6:
                        terapkan_warna_status(item, text)
                    self.tblDashboardRingkasan.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat dashboard:\n{exc}")
