from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import terapkan_warna_status
from model.connectiondb import format_rupiah, format_tanggal


#Controller menu Jadwal Simpanan Wajib pada halaman Anggota.
class AnggotaSimpananWajibMixin:

    def _init_anggota_simpanan_wajib(self):
        self.cmbFilterStatusWajib.currentIndexChanged.connect(lambda _i: self.muat_jadwal_simpanan_wajib())
        self.btnRefreshSimpananWajib.clicked.connect(self.muat_ulang_simpanan_wajib)

    def muat_ulang_simpanan_wajib(self):
        self.cmbFilterStatusWajib.blockSignals(True)
        self.cmbFilterStatusWajib.setCurrentIndex(0)
        self.cmbFilterStatusWajib.blockSignals(False)
        self.muat_jadwal_simpanan_wajib()

    def muat_jadwal_simpanan_wajib(self):
        try:
            status_filter = self.cmbFilterStatusWajib.currentText()
            rows = self.simpanan_model.get_jadwal_simpanan_wajib(
                self.id_anggota, status_filter=status_filter
            )
            self.tblJadwalSimpananWajib.setRowCount(0)
            for r in rows:
                row = self.tblJadwalSimpananWajib.rowCount()
                self.tblJadwalSimpananWajib.insertRow(row)
                vals = [
                    str(r["periode_ke"]),
                    str(r["periode_label"]),
                    format_tanggal(r["tgl_jatuh_tempo"]),
                    format_tanggal(r["tgl_bayar"]),
                    format_rupiah(r["nominal"]) if r["nominal"] > 0 else "-",
                    format_rupiah(r["denda"]) if r["denda"] > 0 else "Rp 0",
                    str(r["status"]),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setTextAlignment(QtCore.Qt.AlignCenter)
                    elif col in (4, 5):
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col == 6:
                        terapkan_warna_status(item, text)
                    self.tblJadwalSimpananWajib.setItem(row, col, item)

            self.lblTotalBarisWajib.setText(f"Menampilkan {len(rows)} periode")
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat jadwal simpanan wajib:\n{exc}")
