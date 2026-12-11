import html

from PyQt5 import QtCore, QtGui, QtPrintSupport, QtWidgets

from controller.ui_helper import terapkan_warna_status
from model.connectiondb import format_rupiah, format_tanggal
from ui.laporan_kolom import ganti_kolom_laporan, kolom_aktif


#Controller menu Laporan Keuangan pada halaman Admin.
class AdminLaporanMixin:

    # Inisialisasi filter tanggal, tipe laporan, tombol Muat Ulang, dan ekspor PDF
    #Hubungkan kontrol filter periode, tipe laporan, Muat Ulang, dan Cetak PDF.
    def _init_admin_laporan(self):
        self.muat_data_laporan = self.muat_laporan
        tahun_ini = QtCore.QDate.currentDate().year()
        self.dateDari.blockSignals(True)
        self.dateSampai.blockSignals(True)
        self.dateDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dateSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        self.dateDari.blockSignals(False)
        self.dateSampai.blockSignals(False)

        self.dateDari.dateChanged.connect(lambda _d: self.muat_laporan())
        self.dateSampai.dateChanged.connect(lambda _d: self.muat_laporan())
        self.btnTampilkanLaporan.clicked.connect(self.muat_ulang_laporan)
        self.btnCetakPdf.clicked.connect(self.ekspor_pdf)

    # Mengembalikan seluruh filter laporan ke setelan default sistem dan memuat ulang data
    #Reset periode tanggal & tipe laporan ke default sistem lalu perbarui kolom & data.
    def muat_ulang_laporan(self):
        tahun_ini = QtCore.QDate.currentDate().year()
        for widget in (self.dateDari, self.dateSampai, self.cmbTipeLaporan):
            widget.blockSignals(True)
        self.dateDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dateSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        self.cmbTipeLaporan.setCurrentIndex(0)
        for widget in (self.dateDari, self.dateSampai, self.cmbTipeLaporan):
            widget.blockSignals(False)
        ganti_kolom_laporan(self, 0)

    # Memuat data laporan keuangan sesuai periode dan tipe laporan yang dipilih
    #Ambil data laporan dari model dan isi tabel laporan sesuai kolom aktif.
    def muat_laporan(self):
        try:
            tipe = self.cmbTipeLaporan.currentIndex()
            tgl_dari = self.dateDari.date().toString("yyyy-MM-dd")
            tgl_sampai = self.dateSampai.date().toString("yyyy-MM-dd")
            rows, total_nominal = self.pinjaman_model.get_laporan(tipe, tgl_dari, tgl_sampai)

            cols = kolom_aktif(self)
            angka_cols = getattr(self, "kolom_angka_laporan", set())
            self.tblLaporan.setRowCount(0)

            for no, r in enumerate(rows, start=1):
                row = self.tblLaporan.rowCount()
                self.tblLaporan.insertRow(row)

                if tipe == 0:
                    vals = [
                        str(no),
                        format_tanggal(r["tgl_bergabung"]),
                        str(r["kode_anggota"]),
                        str(r["nama_lengkap"]),
                        str(r["nik"]),
                        str(r["no_hp"]),
                        format_rupiah(r["saldo"]),
                        str(r["status"]).capitalize(),
                    ]
                elif tipe == 1:
                    vals = [
                        str(no),
                        format_tanggal(r["tanggal"]),
                        str(r["kode_transaksi"]),
                        str(r["nama_anggota"]),
                        str(r["jenis"]).title(),
                        format_rupiah(r["nominal"]),
                        format_rupiah(r["saldo_sesudah"]),
                        str(r["petugas"]),
                    ]
                elif tipe == 2:
                    vals = [
                        str(no),
                        format_tanggal(r["tanggal_pengajuan"]),
                        str(r["kode"]),
                        str(r["nama_anggota"]),
                        format_rupiah(r["nominal"]),
                        f"{int(r['tenor'])} bln",
                        f"{float(r['suku_bunga']):.2f}%",
                        str(r["status"]).capitalize(),
                    ]
                else:
                    vals = [
                        str(no),
                        format_tanggal(r["tgl_jatuh_tempo"]),
                        str(r["kode_angsuran"]),
                        str(r["nama_anggota"]),
                        str(r["angsuran_ke"]),
                        format_rupiah(r["total"]),
                        format_rupiah(r["nominal_denda"]),
                        str(r["status"]).replace("_", " ").title(),
                    ]

                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 0:
                        item.setTextAlignment(QtCore.Qt.AlignCenter)
                    elif col < len(cols) and cols[col] in {"Saldo", "Nominal", "Saldo Akhir", "Total", "Denda"}:
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col < len(cols) and cols[col] in angka_cols:
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    elif col < len(cols) and cols[col] == "Status":
                        terapkan_warna_status(item, text)
                    self.tblLaporan.setItem(row, col, item)

            self.lblRingkasanLaporan.setText(
                f"Total Data: {len(rows)}  |  Total Nominal: {format_rupiah(total_nominal)}"
            )
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat laporan:\n{exc}")

    # Mengambil daftar header dan seluruh baris tabel laporan untuk keperluan ekspor
    #Ekstrak header aktif dan isi sel tabel laporan menjadi list 2 dimensi.
    def _ambil_data_tabel_laporan(self):
        headers = kolom_aktif(self)
        data = []
        for r in range(self.tblLaporan.rowCount()):
            baris = []
            for c in range(self.tblLaporan.columnCount()):
                item = self.tblLaporan.item(r, c)
                baris.append(item.text() if item else "")
            data.append(baris)
        return headers, data

    # Mengekspor isi tabel laporan keuangan ke berkas PDF
    #Render tabel laporan ke dokumen HTML lalu cetak ke file PDF.
    def ekspor_pdf(self):
        headers, rows = self._ambil_data_tabel_laporan()
        if not rows:
            QtWidgets.QMessageBox.information(self, "Info", "Tidak ada data laporan untuk dicetak ke PDF.")
            return

        nama_default = self.cmbTipeLaporan.currentText().lower().replace(" ", "_")
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Simpan Laporan PDF", f"{nama_default}.pdf", "PDF Files (*.pdf)"
        )
        if not path:
            return

        try:
            th = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
            trs = []
            for row in rows:
                tds = "".join(f"<td>{html.escape(str(cell))}</td>" for cell in row)
                trs.append(f"<tr>{tds}</tr>")

            konten_html = f"""
            <html><head><style>
            body {{ font-family: Arial, sans-serif; font-size: 10pt; }}
            h2 {{ color: #1F4E46; margin-bottom: 4px; }}
            p {{ color: #4A615D; margin-top: 2px; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
            th {{ background-color: #1F4E46; color: #FFFFFF; padding: 6px; border: 1px solid #C8D7D3; text-align: left; }}
            td {{ padding: 5px; border: 1px solid #C8D7D3; }}
            tr:nth-child(even) td {{ background-color: #F6FAF8; }}
            .summary {{ margin-top: 12px; font-weight: bold; color: #1B3B36; }}
            </style></head><body>
            <h2>Koperasi Simpan Pinjam - {html.escape(self.cmbTipeLaporan.currentText())}</h2>
            <p>Periode: {html.escape(self.dateDari.text())} s/d {html.escape(self.dateSampai.text())}</p>
            <table><thead><tr>{th}</tr></thead><tbody>{''.join(trs)}</tbody></table>
            <p class="summary">{html.escape(self.lblRingkasanLaporan.text())}</p>
            </body></html>
            """

            printer = QtPrintSupport.QPrinter(QtPrintSupport.QPrinter.HighResolution)
            printer.setOutputFormat(QtPrintSupport.QPrinter.PdfFormat)
            printer.setOutputFileName(path)
            doc = QtGui.QTextDocument()
            doc.setHtml(konten_html)
            doc.print_(printer)
            QtWidgets.QMessageBox.information(self, "Berhasil", f"Laporan PDF berhasil disimpan ke:\n{path}")
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal menyimpan PDF:\n{exc}")
