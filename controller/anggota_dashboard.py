from PyQt5 import QtCore, QtWidgets

from controller.dialog_profil_anggota import DialogProfilAnggota
from controller.dialog_simulasi_angsuran import DialogSimulasiAngsuran
from controller.ui_helper import tampilkan_pesan_detail, terapkan_warna_status
from model.connectiondb import format_rupiah, format_tanggal


#Controller menu Dashboard & Saldo pada halaman Anggota.
class AnggotaDashboardMixin:

    # Inisialisasi tombol profil, simulasi, muat ulang, dan navigasi cepat Dashboard Anggota
    #Hubungkan tombol-tombol pada halaman Dashboard Anggota.
    def _init_anggota_dashboard(self):
        self.btnProfilAnggota.clicked.connect(self.buka_profil)
        self.btnSimulasiCepat.clicked.connect(self.lihat_saldo)
        self.btnRefreshDashboard.clicked.connect(self.muat_dashboard)
        self.btnDashLihatSemuaAngsuran.clicked.connect(self.ke_halaman_angsuran)
        self.btnDashLihatSemuaSimpananWajib.clicked.connect(self.ke_halaman_simpanan_wajib)
        self.btnDashLihatSemuaTransaksi.clicked.connect(self.ke_halaman_transaksi)

    # Berpindah ke menu Riwayat Transaksi dari tombol pintas Dashboard
    #Aktifkan menu sidebar Riwayat Transaksi dan tampilkan halamannya.
    def ke_halaman_transaksi(self):
        self.btnNavTransaksi.setChecked(True)
        self.pindah_halaman(2, "Riwayat Transaksi")

    # Berpindah ke menu Jadwal Angsuran dari tombol pintas Dashboard
    #Aktifkan menu sidebar Jadwal Angsuran dan tampilkan halamannya.
    def ke_halaman_angsuran(self):
        self.btnNavAngsuran.setChecked(True)
        self.pindah_halaman(3, "Jadwal Angsuran")

    # Berpindah ke menu Jadwal Simpanan Wajib dari tombol pintas Dashboard
    def ke_halaman_simpanan_wajib(self):
        self.btnNavSimpananWajib.setChecked(True)
        self.pindah_halaman(4, "Jadwal Simpanan Wajib")

    # Memuat ringkasan saldo simpanan, sisa pinjaman, angsuran terdekat, dan transaksi terakhir
    #Ambil data keuangan terkini anggota lalu perbarui kartu dan kedua tabel dashboard.
    def muat_dashboard(self):
        try:
            self.anggota_data = self.anggota_model.get_by_user_id(self.user_data["id_user"])
            a = self.anggota_data
            self.lblWelcomeNama.setText(f"Selamat Datang, {a['nama_lengkap']}")
            self.lblWelcomeMeta.setText(
                f"ID Anggota: {a['kode_anggota']}  •  Status: {str(a['status']).capitalize()}  •  "
                f"Bergabung sejak: {format_tanggal(a['tgl_bergabung'])}"
            )

            pokok = float(a["saldo_pokok"] or 0)
            wajib = float(a["saldo_wajib"] or 0)
            sukarela = float(a["saldo_sukarela"] or 0)
            total = float(a["saldo_total"] or 0)

            kewajiban = self.pinjaman_model.get_ringkasan_kewajiban(self.id_anggota)
            sisa_pinjaman = float(kewajiban["sisa_angsuran"] or 0) + float(kewajiban["denda_berjalan"] or 0)

            self.lblValTotalSimpanan.setText(format_rupiah(total))
            self.lblValPokokWajib.setText(format_rupiah(pokok + wajib))
            self.lblValSukarela.setText(format_rupiah(sukarela))
            self.lblValSisaPinjaman.setText(format_rupiah(sisa_pinjaman))

            # Tabel angsuran terdekat
            angsuran_rows = self.angsuran_model.get_angsuran_berikutnya(self.id_anggota, limit=6)
            self.tblDashAngsuran.setRowCount(0)
            for r in angsuran_rows:
                row = self.tblDashAngsuran.rowCount()
                self.tblDashAngsuran.insertRow(row)
                vals = [
                    str(r["kode_pinjaman"]),
                    str(r["angsuran_ke"]),
                    format_tanggal(r["tgl_jatuh_tempo"]),
                    format_rupiah(r["nominal_total"]),
                    str(r["status"]).replace("_", " ").title(),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 1:
                        item.setTextAlignment(QtCore.Qt.AlignCenter)
                    elif col == 3:
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col == 4:
                        terapkan_warna_status(item, text)
                    self.tblDashAngsuran.setItem(row, col, item)

            # Tabel jadwal pembayaran simpanan wajib terdekat
            wajib_rows = self.simpanan_model.get_jadwal_simpanan_wajib(self.id_anggota, limit=6)
            self.tblDashSimpananWajib.setRowCount(0)
            for r in wajib_rows:
                row = self.tblDashSimpananWajib.rowCount()
                self.tblDashSimpananWajib.insertRow(row)
                vals = [
                    str(r["periode_label"]),
                    format_tanggal(r["tgl_jatuh_tempo"]),
                    format_tanggal(r["tgl_bayar"]),
                    format_rupiah(r["denda"]) if r["denda"] > 0 else "Rp 0",
                    str(r["status"]),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 3:
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    elif col == 4:
                        terapkan_warna_status(item, text)
                    self.tblDashSimpananWajib.setItem(row, col, item)

            # Tabel transaksi terakhir
            trx_rows = self.simpanan_model.get_riwayat_anggota(self.id_anggota, limit=6)
            self.tblDashTransaksi.setRowCount(0)
            for r in trx_rows:
                row = self.tblDashTransaksi.rowCount()
                self.tblDashTransaksi.insertRow(row)
                vals = [
                    format_tanggal(r["tanggal"]),
                    str(r["kode"]),
                    str(r["jenis_transaksi"]),
                    format_rupiah(r["nominal"]),
                    str(r["keterangan"] or "-"),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col == 3:
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    self.tblDashTransaksi.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat dashboard anggota:\n{exc}")

    # Membuka dialog profil anggota beserta form ubah password
    #Muat profil anggota terbaru dan tampilkan dialog Profil Saya.
    def buka_profil(self):
        self.anggota_data = self.anggota_model.get_by_user_id(self.user_data["id_user"])
        dialog = DialogProfilAnggota(self.anggota_data)
        dialog.exec_()

    # Menampilkan rincian seluruh saldo dan semua jenis simpanan anggota
    def lihat_saldo(self):
        try:
            self.anggota_data = self.anggota_model.get_by_user_id(self.user_data["id_user"])
            a = self.anggota_data
            rincian = self.simpanan_model.get_rincian_saldo_semua_kategori(self.id_anggota)
            kewajiban = self.pinjaman_model.get_ringkasan_kewajiban(self.id_anggota)
            sisa_pinjaman = float(kewajiban["sisa_angsuran"] or 0) + float(kewajiban["denda_berjalan"] or 0)

            rows = [
                ("ID Anggota", a["kode_anggota"]),
                ("Nama Anggota", a["nama_lengkap"]),
                ("Status", str(a["status"]).capitalize()),
            ]
            for item_s in rincian["rincian"]:
                rows.append((item_s["nama_parameter"], format_rupiah(item_s["saldo"])))
            rows.append(("Total Saldo Simpanan", format_rupiah(rincian["total"])))
            rows.append(("Sisa Tagihan Pinjaman", format_rupiah(sisa_pinjaman)))

            tampilkan_pesan_detail(self, "Rincian Saldo & Simpanan Anggota", rows)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat rincian saldo:\n{exc}")

    # Membuka dialog kalkulator simulasi angsuran pinjaman (digunakan oleh menu Pengajuan Pinjaman)
    def buka_simulasi(self):
        dialog = DialogSimulasiAngsuran()
        if dialog.exec_() == QtWidgets.QDialog.Accepted and dialog.data_ajukan:
            self.buka_tambah_pengajuan(prefill=dialog.data_ajukan)
