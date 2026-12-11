from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import tampilkan_pesan_detail, terapkan_warna_status
from model.connectiondb import format_rupiah, format_tanggal


#Controller menu Jadwal Angsuran pada halaman Anggota.
class AnggotaJadwalAngsuranMixin:

    # Inisialisasi filter pinjaman, filter status, tombol Muat Ulang, dan detail angsuran
    #Hubungkan seluruh kontrol filter dan aksi pada menu Jadwal Angsuran Anggota.
    def _init_anggota_jadwal_angsuran(self):
        self.cmbPilihPinjaman.currentIndexChanged.connect(lambda _i: self.muat_jadwal_angsuran())
        self.cmbStatusAngsuran.currentIndexChanged.connect(lambda _i: self.muat_jadwal_angsuran())
        self.btnRefreshAngsuran.clicked.connect(lambda: self.muat_halaman_angsuran(reset_filter=True))
        self.btnDetailAngsuran.clicked.connect(self.lihat_detail_angsuran)

    # Memuat daftar pinjaman anggota pada dropdown filter dan mereset filter jika diminta
    #Isi pilihan pinjaman anggota, kembalikan ke default jika reset_filter=True, lalu muat jadwal.
    def muat_halaman_angsuran(self, reset_filter=False):
        try:
            selected_id = None if reset_filter else self.cmbPilihPinjaman.currentData()
            self.cmbPilihPinjaman.blockSignals(True)
            self.cmbPilihPinjaman.clear()
            self.cmbPilihPinjaman.addItem("Semua Pinjaman", None)

            pinjaman_list = self.pinjaman_model.get_pinjaman_anggota(self.id_anggota)
            idx_restore = 0
            for idx, p in enumerate(pinjaman_list, start=1):
                label = f"{p['kode_pinjaman']} ({format_rupiah(p['jumlah_pinjaman'])}) - {str(p['status']).capitalize()}"
                self.cmbPilihPinjaman.addItem(label, p["id_pinjaman"])
                if selected_id is not None and int(p["id_pinjaman"]) == int(selected_id):
                    idx_restore = idx
            self.cmbPilihPinjaman.setCurrentIndex(idx_restore)
            self.cmbPilihPinjaman.blockSignals(False)

            if reset_filter:
                self.cmbStatusAngsuran.blockSignals(True)
                self.cmbStatusAngsuran.setCurrentIndex(0)
                self.cmbStatusAngsuran.blockSignals(False)

            self.muat_jadwal_angsuran()
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat daftar pinjaman:\n{exc}")

    # Memuat ringkasan kewajiban dan tabel jadwal angsuran anggota
    #Ambil ringkasan kewajiban & baris jadwal angsuran sesuai filter pinjaman dan status.
    def muat_jadwal_angsuran(self):
        try:
            id_pinjaman = self.cmbPilihPinjaman.currentData()
            status = self.cmbStatusAngsuran.currentText()

            kewajiban = self.pinjaman_model.get_ringkasan_kewajiban(self.id_anggota, id_pinjaman=id_pinjaman)
            sisa_plus_denda = float(kewajiban["sisa_angsuran"] or 0) + float(kewajiban["denda_berjalan"] or 0)
            self.lblValTotalKewajiban.setText(format_rupiah(kewajiban["total_kewajiban"]))
            self.lblValSudahDibayar.setText(format_rupiah(kewajiban["sudah_dibayar"]))
            self.lblValSisaTagihan.setText(format_rupiah(sisa_plus_denda))

            rows = self.angsuran_model.select_data_tabel(
                status=status, keyword="", id_anggota=self.id_anggota, id_pinjaman=id_pinjaman
            )
            self.tblJadwalAngsuran.setRowCount(0)
            for r in rows:
                row = self.tblJadwalAngsuran.rowCount()
                self.tblJadwalAngsuran.insertRow(row)

                if r["total_bayar"] is not None:
                    total_tagihan = float(r["total_bayar"])
                else:
                    total_tagihan = float(r["nominal_pokok"]) + float(r["nominal_bunga"]) + float(r["nominal_denda"])

                vals = [
                    str(r["kode_pinjaman"]),
                    str(r["angsuran_ke"]),
                    format_tanggal(r["tgl_jatuh_tempo"]),
                    format_rupiah(r["nominal_pokok"]),
                    format_rupiah(r["nominal_bunga"]),
                    format_rupiah(r["nominal_denda"]),
                    format_rupiah(total_tagihan),
                    format_tanggal(r["tanggal_bayar"]),
                    str(r["status"]).replace("_", " ").title(),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, r)
                    elif col == 1:
                        item.setTextAlignment(QtCore.Qt.AlignCenter)
                    elif col in (3, 4, 5, 6):
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col == 8:
                        terapkan_warna_status(item, text)
                    self.tblJadwalAngsuran.setItem(row, col, item)

            self.lblTotalBarisAngsuran.setText(f"{len(rows)} jadwal angsuran")
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat jadwal angsuran:\n{exc}")

    # Menampilkan popup detail angsuran dan rincian denda keterlambatan
    #Tampilkan rincian angsuran & denda untuk baris jadwal angsuran yang dipilih.
    def lihat_detail_angsuran(self):
        row = self.tblJadwalAngsuran.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih baris angsuran pada tabel terlebih dahulu!")
            return
        r = self.tblJadwalAngsuran.item(row, 0).data(QtCore.Qt.UserRole)
        if not r:
            return
        total_tagihan = (
            float(r["total_bayar"])
            if r["total_bayar"] is not None
            else float(r["nominal_pokok"]) + float(r["nominal_bunga"]) + float(r["nominal_denda"])
        )
        rows = [
            ("Kode Angsuran", r["kode_angsuran"]),
            ("ID Pinjaman", r["kode_pinjaman"]),
            ("Angsuran Ke-", r["angsuran_ke"]),
            ("Jatuh Tempo", format_tanggal(r["tgl_jatuh_tempo"])),
            ("Pokok", format_rupiah(r["nominal_pokok"])),
            ("Bunga", format_rupiah(r["nominal_bunga"])),
            ("Hari Terlambat", f"{r['hari_terlambat']} hari"),
            ("Denda", format_rupiah(r["nominal_denda"])),
            ("Total Tagihan", format_rupiah(total_tagihan)),
            ("Tanggal Bayar", format_tanggal(r["tanggal_bayar"])),
            ("Status", str(r["status"]).replace("_", " ").title()),
        ]
        tampilkan_pesan_detail(self, "Detail Angsuran & Denda", rows)
