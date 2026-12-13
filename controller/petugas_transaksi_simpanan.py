from PyQt5 import QtCore, QtWidgets

from controller.ui_helper import tampilkan_pesan_detail
from model.connectiondb import format_rupiah, format_tanggal


KATEGORI_MAP = {
    "Simpanan Wajib": "wajib",
    "Simpanan Sukarela": "sukarela",
    "Simpanan Pokok": "pokok",
}


#Controller menu Transaksi Simpanan pada halaman Petugas.
class PetugasTransaksiSimpananMixin:

    # Inisialisasi filter periode, live search, tombol Muat Ulang, dan form transaksi simpanan
    #Hubungkan filter periode, pencarian, Muat Ulang, dropdown anggota, cek saldo, dan simpan transaksi.
    def _init_petugas_transaksi_simpanan(self):
        self._denda_simpanan_terakhir = 0.0
        self._kategori_sebelumnya_tetap = False
        self._param_simpanan_map = {}
        tahun_ini = QtCore.QDate.currentDate().year()
        self.dateSimpananDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dateSimpananSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        self.dateSimpananBayar.setDate(QtCore.QDate.currentDate())
        self.dateSimpananDari.dateChanged.connect(lambda _d: self.muat_tabel_simpanan())
        self.dateSimpananSampai.dateChanged.connect(lambda _d: self.muat_tabel_simpanan())
        self.btnFilterSimpanan.clicked.connect(self.muat_ulang_simpanan)
        self.txtCariSimpanan.textChanged.connect(lambda _t: self.muat_tabel_simpanan())
        self.txtCariSimpanan.returnPressed.connect(self.muat_tabel_simpanan)
        self.cmbFilterJenisSimpanan.currentIndexChanged.connect(lambda _i: self.muat_tabel_simpanan())
        self.cmbFilterKategoriSimpanan.currentIndexChanged.connect(lambda _i: self.muat_tabel_simpanan())
        self.cmbSimpananNamaAnggota.currentIndexChanged.connect(self._on_pilih_anggota_simpanan)
        self.cmbJenisSimpanan.currentIndexChanged.connect(lambda _i: self._perbarui_denda_otomatis_simpanan())
        self.cmbKategoriSimpanan.currentIndexChanged.connect(lambda _i: self._perbarui_denda_otomatis_simpanan())
        self.dateSimpananBayar.dateChanged.connect(lambda _d: self._perbarui_denda_otomatis_simpanan())
        self.btnCekSaldoAnggota.clicked.connect(self.cek_saldo_anggota)
        self.btnSimpanTransaksiSimpanan.clicked.connect(self.simpan_transaksi_simpanan)
        self.btnResetSimpanan.clicked.connect(self.reset_form_simpanan)
        self.muat_dropdown_kategori_simpanan()

    # Memuat kategori simpanan aktif (tanpa Pokok) ke form & semua kategori ke filter tabel
    def muat_dropdown_kategori_simpanan(self):
        try:
            kat_form_prev = self.cmbKategoriSimpanan.currentData()
            kat_filter_prev = self.cmbFilterKategoriSimpanan.currentData()

            semua = self.param_simpanan_model.get_semua()
            aktif_non_pokok = self.param_simpanan_model.get_aktif(include_pokok=False)
            self._param_simpanan_map = {str(p["kode_kategori"]): p for p in semua}

            self.cmbFilterKategoriSimpanan.blockSignals(True)
            self.cmbFilterKategoriSimpanan.clear()
            self.cmbFilterKategoriSimpanan.addItem("Semua Kategori", None)
            idx_f = 0
            for idx, p in enumerate(semua, start=1):
                self.cmbFilterKategoriSimpanan.addItem(str(p["nama_parameter"]), str(p["kode_kategori"]))
                if kat_filter_prev and str(p["kode_kategori"]) == str(kat_filter_prev):
                    idx_f = idx
            self.cmbFilterKategoriSimpanan.setCurrentIndex(idx_f)
            self.cmbFilterKategoriSimpanan.blockSignals(False)

            self.cmbKategoriSimpanan.blockSignals(True)
            self.cmbKategoriSimpanan.clear()
            idx_k = 0
            for idx, p in enumerate(aktif_non_pokok):
                self.cmbKategoriSimpanan.addItem(str(p["nama_parameter"]), str(p["kode_kategori"]))
                if kat_form_prev and str(p["kode_kategori"]) == str(kat_form_prev):
                    idx_k = idx
            if self.cmbKategoriSimpanan.count() > 0:
                self.cmbKategoriSimpanan.setCurrentIndex(idx_k)
            self.cmbKategoriSimpanan.blockSignals(False)
            self._perbarui_denda_otomatis_simpanan()
        except Exception as exc:
            self.cmbFilterKategoriSimpanan.blockSignals(False)
            self.cmbKategoriSimpanan.blockSignals(False)
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat kategori simpanan:\n{exc}")

    # Hitung otomatis denda simpanan bila setoran terlambat, terapkan aturan nominal tetap/bebas, dan totalkan ke Nominal
    def _perbarui_denda_otomatis_simpanan(self):
        denda = 0.0
        jenis = self.cmbJenisSimpanan.currentText().strip().lower()
        kode_kat = self.cmbKategoriSimpanan.currentData()
        anggota = self.cmbSimpananNamaAnggota.currentData()
        if jenis == "setoran" and kode_kat and anggota:
            try:
                tgl_bayar = self.dateSimpananBayar.date().toString("yyyy-MM-dd")
                denda = float(
                    self.simpanan_model.hitung_denda_setoran(anggota["id_anggota"], kode_kat, tgl_bayar) or 0
                )
            except Exception:
                denda = 0.0

        param = self._param_simpanan_map.get(str(kode_kat or ""), {})
        tipe_nominal = str(param.get("tipe_nominal") or "bebas").strip().lower()
        nominal_min = float(param.get("nominal_minimal") or 0)

        self.spnSimpananDenda.setValue(denda)
        if jenis == "setoran" and tipe_nominal == "tetap":
            self.spnNominalSimpanan.setReadOnly(True)
            self.spnNominalSimpanan.setButtonSymbols(QtWidgets.QAbstractSpinBox.NoButtons)
            self.spnNominalSimpanan.setValue(nominal_min + denda)
            self._kategori_sebelumnya_tetap = True
        else:
            self.spnNominalSimpanan.setReadOnly(False)
            self.spnNominalSimpanan.setButtonSymbols(QtWidgets.QAbstractSpinBox.UpDownArrows)
            if self._kategori_sebelumnya_tetap:
                base_nom = 0.0
            else:
                base_nom = max(0.0, float(self.spnNominalSimpanan.value()) - float(self._denda_simpanan_terakhir))
            self.spnNominalSimpanan.setValue(base_nom + denda)
            self._kategori_sebelumnya_tetap = False
        self._denda_simpanan_terakhir = denda

    # Memuat daftar anggota aktif terdaftar ke dropdown Nama Anggota form simpanan
    #Isi dropdown hanya dengan anggota aktif dan pertahankan pilihan sebelumnya bila masih aktif.
    def muat_dropdown_anggota_simpanan(self):
        try:
            terpilih_sebelumnya = self.cmbSimpananNamaAnggota.currentData()
            id_sebelumnya = int(terpilih_sebelumnya["id_anggota"]) if terpilih_sebelumnya else None

            daftar = self.anggota_model.get_daftar_aktif()
            self.cmbSimpananNamaAnggota.blockSignals(True)
            self.cmbSimpananNamaAnggota.clear()
            self.cmbSimpananNamaAnggota.addItem("-- Pilih Nama Anggota --", None)

            indeks_pilih = 0
            for idx, m in enumerate(daftar, start=1):
                self.cmbSimpananNamaAnggota.addItem(str(m["nama_lengkap"]), m)
                self.cmbSimpananNamaAnggota.setItemData(
                    idx, f"{m['kode_anggota']} - {m['nama_lengkap']}", QtCore.Qt.ToolTipRole
                )
                if id_sebelumnya is not None and int(m["id_anggota"]) == id_sebelumnya:
                    indeks_pilih = idx

            self.cmbSimpananNamaAnggota.setCurrentIndex(indeks_pilih)
            self.cmbSimpananNamaAnggota.blockSignals(False)
            self._on_pilih_anggota_simpanan()
        except Exception as exc:
            self.cmbSimpananNamaAnggota.blockSignals(False)
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat daftar anggota aktif:\n{exc}")

    # Mengisi otomatis ID anggota sesuai pilihan dropdown Nama Anggota
    #Perbarui state anggota_simpanan_terpilih dan kolom ID Anggota saat dropdown berubah.
    def _on_pilih_anggota_simpanan(self):
        data = self.cmbSimpananNamaAnggota.currentData()
        if not data:
            self.anggota_simpanan_terpilih = None
            self.txtSimpananIdAnggota.clear()
            self._perbarui_denda_otomatis_simpanan()
            return
        self.anggota_simpanan_terpilih = data
        self.txtSimpananIdAnggota.setText(str(data["kode_anggota"]))
        self._perbarui_denda_otomatis_simpanan()

    # Mengembalikan seluruh filter Transaksi Simpanan Petugas ke default dan memuat ulang data
    #Reset tanggal, jenis simpanan, kategori, dan kolom pencarian ke default lalu refresh tabel & dropdown.
    def muat_ulang_simpanan(self):
        tahun_ini = QtCore.QDate.currentDate().year()
        for w in (
            self.dateSimpananDari,
            self.dateSimpananSampai,
            self.cmbFilterJenisSimpanan,
            self.cmbFilterKategoriSimpanan,
            self.txtCariSimpanan,
        ):
            w.blockSignals(True)
        self.dateSimpananDari.setDate(QtCore.QDate(tahun_ini, 1, 1))
        self.dateSimpananSampai.setDate(QtCore.QDate(tahun_ini, 12, 31))
        self.cmbFilterJenisSimpanan.setCurrentIndex(0)
        self.cmbFilterKategoriSimpanan.setCurrentIndex(0)
        self.txtCariSimpanan.clear()
        for w in (
            self.dateSimpananDari,
            self.dateSimpananSampai,
            self.cmbFilterJenisSimpanan,
            self.cmbFilterKategoriSimpanan,
            self.txtCariSimpanan,
        ):
            w.blockSignals(False)
        self.muat_dropdown_kategori_simpanan()
        self.muat_dropdown_anggota_simpanan()
        self.muat_tabel_simpanan()

    # Memuat data riwayat transaksi simpanan ke dalam tabel
    #Ambil transaksi simpanan sesuai periode, jenis, kategori, & kata kunci lalu isi tabel.
    def muat_tabel_simpanan(self):
        try:
            tgl_dari = self.dateSimpananDari.date().toString("yyyy-MM-dd")
            tgl_sampai = self.dateSimpananSampai.date().toString("yyyy-MM-dd")
            jenis = self.cmbFilterJenisSimpanan.currentText()
            kategori = self.cmbFilterKategoriSimpanan.currentData() or "Semua Kategori"
            keyword = self.txtCariSimpanan.text()
            rows = self.simpanan_model.select_data_tabel(tgl_dari, tgl_sampai, jenis, kategori, keyword)

            self.tblTransaksiSimpanan.setRowCount(0)
            for r in rows:
                row = self.tblTransaksiSimpanan.rowCount()
                self.tblTransaksiSimpanan.insertRow(row)
                vals = [
                    str(r["kode_transaksi"]),
                    format_tanggal(r["tanggal"]),
                    str(r["kode_anggota"]),
                    str(r["nama_anggota"]),
                    str(r["jenis"]).capitalize(),
                    str(r.get("nama_kategori") or r["kategori"]).strip(),
                    format_rupiah(r["nominal"]),
                    format_rupiah(r["saldo_sesudah"]),
                    str(r["keterangan"] or "-"),
                ]
                for col, text in enumerate(vals):
                    item = QtWidgets.QTableWidgetItem(text)
                    if col in (6, 7):
                        item.setTextAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    self.tblTransaksiSimpanan.setItem(row, col, item)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memuat transaksi simpanan:\n{exc}")

    # Menampilkan rincian saldo simpanan anggota terpilih (Pokok, Wajib, Sukarela, Total) dalam popup
    #Ambil saldo terkini anggota dari database lalu tampilkan dialog rincian saldo.
    def cek_saldo_anggota(self):
        dipilih = self.cmbSimpananNamaAnggota.currentData()
        if not dipilih:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Pilih Nama Anggota terlebih dahulu!")
            return
        try:
            data = self.anggota_model.get_by_kode_or_id(dipilih["id_anggota"])
            if not data:
                self.anggota_simpanan_terpilih = None
                self.txtSimpananIdAnggota.clear()
                QtWidgets.QMessageBox.warning(self, "Tidak Ditemukan", "Data anggota tidak ditemukan.")
                return
            self.anggota_simpanan_terpilih = data
            self.txtSimpananIdAnggota.setText(str(data["kode_anggota"]))
            rincian_saldo = self.simpanan_model.get_rincian_saldo_semua_kategori(data["id_anggota"])
            rows = [
                ("ID Anggota", data["kode_anggota"]),
                ("Nama Anggota", data["nama_lengkap"]),
                ("Status", str(data["status"]).capitalize()),
            ]
            for item_s in rincian_saldo["rincian"]:
                rows.append((item_s["nama_parameter"], format_rupiah(item_s["saldo"])))
            rows.append(("Total Saldo Simpanan", format_rupiah(rincian_saldo["total"])))
            tampilkan_pesan_detail(self, "Rincian Saldo Simpanan Anggota", rows)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memeriksa saldo anggota:\n{exc}")

    # Mengosongkan seluruh isian form transaksi simpanan
    #Bersihkan form pencatatan transaksi setoran/penarikan simpanan.
    def reset_form_simpanan(self):
        self.anggota_simpanan_terpilih = None
        self._denda_simpanan_terakhir = 0.0
        self._kategori_sebelumnya_tetap = False
        self.txtSimpananIdTrx.clear()
        self.cmbSimpananNamaAnggota.setCurrentIndex(0)
        self.txtSimpananIdAnggota.clear()
        self.cmbJenisSimpanan.setCurrentIndex(0)
        self.dateSimpananBayar.blockSignals(True)
        self.dateSimpananBayar.setDate(QtCore.QDate.currentDate())
        self.dateSimpananBayar.blockSignals(False)
        self.spnNominalSimpanan.setValue(0)
        self.muat_dropdown_kategori_simpanan()
        if self.cmbKategoriSimpanan.count() > 0:
            self.cmbKategoriSimpanan.setCurrentIndex(0)
        self._perbarui_denda_otomatis_simpanan()
        self.txtSimpananKeterangan.clear()

    # Menyimpan transaksi setoran atau penarikan simpanan anggota
    #Validasi anggota aktif & nominal transaksi lalu catat ke database.
    def simpan_transaksi_simpanan(self):
        dipilih = self.cmbSimpananNamaAnggota.currentData()
        if not dipilih:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Pilih Nama Anggota terlebih dahulu!")
            return

        try:
            anggota_terkini = self.anggota_model.get_by_kode_or_id(dipilih["id_anggota"])
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal memverifikasi data anggota:\n{exc}")
            return

        if not anggota_terkini:
            QtWidgets.QMessageBox.warning(self, "Tidak Ditemukan", "Data anggota tidak ditemukan.")
            return
        if anggota_terkini["status"] != "aktif":
            QtWidgets.QMessageBox.warning(self, "Peringatan", "Status anggota tidak aktif!")
            self.muat_dropdown_anggota_simpanan()
            return

        nominal = self.spnNominalSimpanan.value()
        if nominal <= 0:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Nominal transaksi harus lebih dari Rp 0!")
            return

        jenis = self.cmbJenisSimpanan.currentText().strip().lower()
        kategori = self.cmbKategoriSimpanan.currentData()
        if not kategori:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Tidak ada kategori simpanan aktif yang dipilih!")
            return
        tgl_bayar = self.dateSimpananBayar.date().toString("yyyy-MM-dd")
        denda = float(self.spnSimpananDenda.value() or 0)
        if jenis == "setoran":
            param = self._param_simpanan_map.get(str(kategori), {})
            tipe_nominal = str(param.get("tipe_nominal") or "bebas").strip().lower()
            nominal_min = float(param.get("nominal_minimal") or 0)
            net_setoran = nominal - denda
            nama_kat = param.get("nama_parameter") or kategori
            if tipe_nominal == "tetap" and abs(net_setoran - nominal_min) > 0.01:
                QtWidgets.QMessageBox.warning(
                    self,
                    "Validasi",
                    f"Nominal setoran untuk {nama_kat} harus tepat {format_rupiah(nominal_min)}"
                    + (f" (ditambah denda {format_rupiah(denda)})." if denda > 0 else "."),
                )
                return
            if tipe_nominal == "bebas" and nominal_min > 0 and net_setoran < nominal_min:
                QtWidgets.QMessageBox.warning(
                    self,
                    "Validasi",
                    f"Nominal setoran minimal untuk {nama_kat} adalah {format_rupiah(nominal_min)}.",
                )
                return
        keterangan = self.txtSimpananKeterangan.text().strip()

        try:
            self.simpanan_model.insert_transaksi(
                anggota_terkini["id_anggota"],
                self.id_petugas,
                jenis,
                kategori,
                nominal,
                keterangan,
                tanggal=tgl_bayar,
                denda=denda,
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Transaksi simpanan berhasil disimpan.")
            self.reset_form_simpanan()
            self.muat_dropdown_anggota_simpanan()
            self.muat_tabel_simpanan()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))
