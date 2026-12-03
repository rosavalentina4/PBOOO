import csv
import html

from PyQt5 import QtCore, QtGui, QtPrintSupport, QtWidgets

from model.ParameterPinjaman import ParameterPinjaman
from model.Pinjaman import Pinjaman
from model.TransaksiSimpanan import TransaksiSimpanan
from model.User import User
from model.connectiondb import format_rupiah, format_tanggal
from ui.admin_main import Ui_AdminMainWindow
from ui.laporan_kolom import kolom_aktif


class HalamanAdmin(QtWidgets.QMainWindow, Ui_AdminMainWindow):
    """Controller halaman utama Admin (Dashboard, User, Bunga & Denda, Laporan, Transaksi)."""

    sinyal_logout = QtCore.pyqtSignal()

    def __init__(self, user_data):
        super().__init__()
        self.setupUi(self)
        self.user_data = user_data

        self.user_model = User()
        self.param_model = ParameterPinjaman()
        self.pinjaman_model = Pinjaman()
        self.simpanan_model = TransaksiSimpanan()

        self.lblUserInfo.setText(f"Login sebagai: {user_data['nama_lengkap']} (Admin)")

        # Navigasi sidebar
        halaman_map = [
            (self.btnNavDashboard, 0, "Dashboard Admin"),
            (self.btnNavUser, 1, "Kelola User"),
            (self.btnNavParameter, 2, "Kelola Parameter Bunga & Denda"),
            (self.btnNavLaporan, 3, "Laporan Keuangan"),
            (self.btnNavTransaksi, 4, "Transaksi Simpanan"),
        ]
        for btn, idx, judul in halaman_map:
            btn.clicked.connect(lambda _c, i=idx, j=judul: self.pindah_halaman(i, j))

        self.btnLogout.clicked.connect(self.kembali)

        # Page 0: Dashboard
        self.btnRefreshDashboard.clicked.connect(self.muat_dashboard)

        # Page 1: Kelola User
        self.btnRefreshUser.clicked.connect(self.muat_tabel_user)
        self.txtCariUser.returnPressed.connect(self.muat_tabel_user)
        self.cmbFilterRoleUser.currentIndexChanged.connect(lambda _i: self.muat_tabel_user())
        self.tblUser.itemSelectionChanged.connect(self.pilih_user)
        self.btnTambahUser.clicked.connect(self.tambah_user)
        self.btnEditUser.clicked.connect(self.ubah_user)
        self.btnHapusUser.clicked.connect(self.hapus_user)
        self.btnResetUser.clicked.connect(self.reset_form_user)

        # Page 2: Bunga & Denda
        self.btnRefreshParam.clicked.connect(self.muat_tabel_parameter)
        self.txtCariParam.returnPressed.connect(self.muat_tabel_parameter)
        self.tblParameter.itemSelectionChanged.connect(self.pilih_parameter)
        self.btnTambahParam.clicked.connect(self.tambah_parameter)
        self.btnUbahParam.clicked.connect(self.ubah_parameter)
        self.btnHapusParam.clicked.connect(self.hapus_parameter)
        self.btnResetParam.clicked.connect(self.reset_form_parameter)

        # Page 3: Laporan (pasang_kolom_laporan sudah dihubungkan oleh Ui_AdminMainWindow.setupUi)
        self.muat_data_laporan = self.muat_laporan
        self.dateDari.dateChanged.connect(lambda _d: self.muat_laporan())
        self.dateSampai.dateChanged.connect(lambda _d: self.muat_laporan())
        self.btnTampilkanLaporan.clicked.connect(self.muat_laporan)
        self.btnCetakExcel.clicked.connect(self.ekspor_excel)
        self.btnCetakPdf.clicked.connect(self.ekspor_pdf)

        # Page 4: Transaksi Simpanan (Mode Lihat)
        self.btnFilterTransaksi.clicked.connect(self.muat_tabel_transaksi)
        self.txtCariTransaksi.returnPressed.connect(self.muat_tabel_transaksi)
        self.cmbJenisTransaksi.currentIndexChanged.connect(lambda _i: self.muat_tabel_transaksi())

        # Muat data awal
        self.pindah_halaman(0, "Dashboard Admin")

    def pindah_halaman(self, idx, judul):
        self.stackedWidget.setCurrentIndex(idx)
        self.lblPageTitle.setText(judul)
        if idx == 0:
            self.muat_dashboard()
        elif idx == 1:
            self.muat_tabel_user()
        elif idx == 2:
            self.muat_tabel_parameter()
        elif idx == 3:
            self.muat_laporan()
        elif idx == 4:
            self.muat_tabel_transaksi()

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------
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
                    str(row_data["kategori"]),
                    str(row_data["nama"]),
                    format_rupiah(row_data["nominal"]),
                    str(row_data["ket"]),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 3:
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblDashboardRingkasan.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat dashboard:\n{exc}")

    # ------------------------------------------------------------------
    # Kelola User
    # ------------------------------------------------------------------
    def muat_tabel_user(self):
        try:
            keyword = self.txtCariUser.text()
            role = self.cmbFilterRoleUser.currentText()
            rows = self.user_model.select_data_tabel(keyword, role)
            self.tblUser.setRowCount(0)
            for r in rows:
                row = self.tblUser.rowCount()
                self.tblUser.insertRow(row)
                vals = [
                    str(r[0]),
                    str(r[1]),
                    str(r[2]),
                    str(r[3]).capitalize(),
                    str(r[4]).capitalize(),
                ]
                for col, val in enumerate(vals):
                    self.tblUser.setItem(row, col, QtWidgets.QTableWidgetItem(val))
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat data user:\n{exc}")

    def pilih_user(self):
        row = self.tblUser.currentRow()
        if row < 0:
            return
        self.txtUserId.setText(self.tblUser.item(row, 0).text())
        self.txtUserNama.setText(self.tblUser.item(row, 1).text())
        self.txtUserUsername.setText(self.tblUser.item(row, 2).text())
        self.txtUserPassword.clear()
        self.txtUserPassword.setPlaceholderText("Kosongkan jika tidak diubah")
        self.cmbUserRole.setCurrentText(self.tblUser.item(row, 3).text())
        self.cmbUserStatus.setCurrentText(self.tblUser.item(row, 4).text())

    def reset_form_user(self):
        self.txtUserId.clear()
        self.txtUserNama.clear()
        self.txtUserUsername.clear()
        self.txtUserPassword.clear()
        self.txtUserPassword.setPlaceholderText("Password akun")
        self.cmbUserRole.setCurrentIndex(0)
        self.cmbUserStatus.setCurrentIndex(0)
        self.tblUser.clearSelection()

    def tambah_user(self):
        nama = self.txtUserNama.text().strip()
        username = self.txtUserUsername.text().strip()
        password = self.txtUserPassword.text()
        role = self.cmbUserRole.currentText()
        status = self.cmbUserStatus.currentText()

        if not nama or not username or not password:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nama, username, dan password wajib diisi!")
            return

        try:
            self.user_model.insert_data(nama, username, password, role, status)
            QtWidgets.QMessageBox.information(self, "Berhasil", "User berhasil ditambahkan.")
            self.reset_form_user()
            self.muat_tabel_user()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    def ubah_user(self):
        id_user = self.txtUserId.text().strip()
        if not id_user:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih user pada tabel terlebih dahulu!")
            return

        nama = self.txtUserNama.text().strip()
        username = self.txtUserUsername.text().strip()
        password = self.txtUserPassword.text()
        role = self.cmbUserRole.currentText()
        status = self.cmbUserStatus.currentText()

        if not nama or not username:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nama lengkap dan username tidak boleh kosong!")
            return

        try:
            self.user_model.update_data(id_user, nama, username, password, role, status)
            QtWidgets.QMessageBox.information(self, "Berhasil", "Data user berhasil diperbarui.")
            self.reset_form_user()
            self.muat_tabel_user()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    def hapus_user(self):
        id_user = self.txtUserId.text().strip()
        if not id_user:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih user pada tabel terlebih dahulu!")
            return
        if int(id_user) == int(self.user_data["id_user"]):
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Tidak dapat menghapus akun yang sedang login!")
            return

        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            "Yakin akan menghapus user ini?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.user_model.delete_data(id_user)
                QtWidgets.QMessageBox.information(self, "Berhasil", "User berhasil dihapus.")
                self.reset_form_user()
                self.muat_tabel_user()
            except Exception as exc:
                QtWidgets.QMessageBox.warning(
                    self,
                    "Gagal",
                    f"User tidak dapat dihapus karena masih terkait dengan data transaksi:\n{exc}",
                )

    # ------------------------------------------------------------------
    # Bunga & Denda
    # ------------------------------------------------------------------
    def muat_tabel_parameter(self):
        try:
            rows = self.param_model.select_data_tabel(self.txtCariParam.text())
            self.tblParameter.setRowCount(0)
            for r in rows:
                row = self.tblParameter.rowCount()
                self.tblParameter.insertRow(row)
                vals = [
                    str(r[0]),
                    str(r[1]),
                    f"{float(r[2]):.2f}",
                    f"{float(r[3]):.2f}",
                    f"{int(r[4])} bln",
                    str(r[5]).capitalize(),
                ]
                for col, val in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(val)
                    if col == 0:
                        item.setData(QtCore.Qt.UserRole, {
                            "id_parameter": r[0],
                            "nama_parameter": r[1],
                            "suku_bunga": float(r[2]),
                            "tarif_denda": float(r[3]),
                            "tenor_maks": int(r[4]),
                            "status": str(r[5]).capitalize(),
                            "keterangan": r[6] or "",
                        })
                    elif col in (2, 3, 4):
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblParameter.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat parameter:\n{exc}")

    def pilih_parameter(self):
        row = self.tblParameter.currentRow()
        if row < 0:
            return
        data = self.tblParameter.item(row, 0).data(QtCore.Qt.UserRole)
        if not data:
            return
        self.txtParamId.setText(str(data["id_parameter"]))
        self.txtParamNama.setText(data["nama_parameter"])
        self.spnSukuBunga.setValue(data["suku_bunga"])
        self.spnTarifDenda.setValue(data["tarif_denda"])
        self.spnTenorMaks.setValue(data["tenor_maks"])
        self.cmbParamStatus.setCurrentText(data["status"])
        self.txtParamKeterangan.setPlainText(data["keterangan"])

    def reset_form_parameter(self):
        self.txtParamId.clear()
        self.txtParamNama.clear()
        self.spnSukuBunga.setValue(0.0)
        self.spnTarifDenda.setValue(0.0)
        self.spnTenorMaks.setValue(12)
        self.cmbParamStatus.setCurrentIndex(0)
        self.txtParamKeterangan.clear()
        self.tblParameter.clearSelection()

    def tambah_parameter(self):
        nama = self.txtParamNama.text().strip()
        if not nama:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nama parameter tidak boleh kosong!")
            return
        try:
            self.param_model.insert_data(
                nama,
                self.spnSukuBunga.value(),
                self.spnTarifDenda.value(),
                self.spnTenorMaks.value(),
                self.cmbParamStatus.currentText(),
                self.txtParamKeterangan.toPlainText(),
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Parameter pinjaman berhasil ditambahkan.")
            self.reset_form_parameter()
            self.muat_tabel_parameter()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    def ubah_parameter(self):
        id_param = self.txtParamId.text().strip()
        if not id_param:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih parameter pada tabel terlebih dahulu!")
            return
        nama = self.txtParamNama.text().strip()
        if not nama:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nama parameter tidak boleh kosong!")
            return
        try:
            self.param_model.update_data(
                id_param,
                nama,
                self.spnSukuBunga.value(),
                self.spnTarifDenda.value(),
                self.spnTenorMaks.value(),
                self.cmbParamStatus.currentText(),
                self.txtParamKeterangan.toPlainText(),
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Parameter pinjaman berhasil diperbarui.")
            self.reset_form_parameter()
            self.muat_tabel_parameter()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))

    def hapus_parameter(self):
        id_param = self.txtParamId.text().strip()
        if not id_param:
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Pilih parameter pada tabel terlebih dahulu!")
            return

        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            "Yakin akan menghapus parameter ini?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.param_model.delete_data(id_param)
                QtWidgets.QMessageBox.information(self, "Berhasil", "Parameter berhasil dihapus.")
                self.reset_form_parameter()
                self.muat_tabel_parameter()
            except Exception as exc:
                QtWidgets.QMessageBox.warning(
                    self,
                    "Gagal",
                    f"Parameter tidak dapat dihapus karena masih dipakai oleh pengajuan pinjaman:\n{exc}",
                )

    # ------------------------------------------------------------------
    # Laporan
    # ------------------------------------------------------------------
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
                    elif col < len(cols) and cols[col] in angka_cols:
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblLaporan.setItem(row, col, item)

            self.lblRingkasanLaporan.setText(
                f"Total Data: {len(rows)}  |  Total Nominal: {format_rupiah(total_nominal)}"
            )
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat laporan:\n{exc}")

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

    def ekspor_excel(self):
        headers, rows = self._ambil_data_tabel_laporan()
        if not rows:
            QtWidgets.QMessageBox.information(self, "Info", "Tidak ada data laporan untuk diekspor.")
            return

        nama_default = self.cmbTipeLaporan.currentText().lower().replace(" ", "_")
        try:
            import openpyxl

            path, _ = QtWidgets.QFileDialog.getSaveFileName(
                self, "Simpan Laporan Excel", f"{nama_default}.xlsx", "Excel Files (*.xlsx)"
            )
            if not path:
                return
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = self.cmbTipeLaporan.currentText()[:31]
            ws.append([self.cmbTipeLaporan.currentText()])
            ws.append([f"Periode: {self.dateDari.text()} s/d {self.dateSampai.text()}"])
            ws.append([])
            ws.append(headers)
            for row in rows:
                ws.append(row)
            ws.append([])
            ws.append([self.lblRingkasanLaporan.text()])
            wb.save(path)
            QtWidgets.QMessageBox.information(self, "Berhasil", f"Laporan Excel disimpan ke:\n{path}")
        except ImportError:
            path, _ = QtWidgets.QFileDialog.getSaveFileName(
                self, "Simpan Laporan (CSV Excel)", f"{nama_default}.csv", "CSV Files (*.csv)"
            )
            if not path:
                return
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow([self.cmbTipeLaporan.currentText()])
                writer.writerow([f"Periode: {self.dateDari.text()} s/d {self.dateSampai.text()}"])
                writer.writerow([])
                writer.writerow(headers)
                writer.writerows(rows)
                writer.writerow([])
                writer.writerow([self.lblRingkasanLaporan.text()])
            QtWidgets.QMessageBox.information(
                self,
                "Berhasil",
                f"Modul openpyxl belum terpasang, laporan diekspor ke CSV (kompatibel Excel):\n{path}",
            )
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal mengekspor laporan:\n{exc}")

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

    # ------------------------------------------------------------------
    # Transaksi Simpanan (Mode Lihat)
    # ------------------------------------------------------------------
    def muat_tabel_transaksi(self):
        try:
            tgl_dari = self.dateTransaksiDari.date().toString("yyyy-MM-dd")
            tgl_sampai = self.dateTransaksiSampai.date().toString("yyyy-MM-dd")
            jenis = self.cmbJenisTransaksi.currentText()
            keyword = self.txtCariTransaksi.text()
            rows = self.simpanan_model.select_data_tabel(tgl_dari, tgl_sampai, jenis, keyword)

            self.tblTransaksi.setRowCount(0)
            total_setoran = 0.0
            total_penarikan = 0.0

            for r in rows:
                row = self.tblTransaksi.rowCount()
                self.tblTransaksi.insertRow(row)
                nom = float(r["nominal"] or 0)
                if r["jenis"] == "setoran":
                    total_setoran += nom
                else:
                    total_penarikan += nom

                vals = [
                    str(r["kode_transaksi"]),
                    format_tanggal(r["tanggal"]),
                    str(r["kode_anggota"]),
                    str(r["nama_anggota"]),
                    f"{r['jenis'].capitalize()} ({r['kategori'].capitalize()})",
                    format_rupiah(nom),
                    format_rupiah(r["saldo_sesudah"]),
                    str(r["nama_petugas"]),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col in (5, 6):
                        item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                    self.tblTransaksi.setItem(row, col, item)

            self.lblTotalTransaksi.setText(
                f"Total Transaksi: {len(rows)}  |  Total Setoran: {format_rupiah(total_setoran)}  |  "
                f"Total Penarikan: {format_rupiah(total_penarikan)}"
            )
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat transaksi:\n{exc}")

    def kembali(self):
        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi",
            "Yakin ingin logout?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            self.close()
            self.sinyal_logout.emit()
