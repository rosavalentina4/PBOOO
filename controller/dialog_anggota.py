from PyQt5 import QtCore, QtWidgets

from model.ParameterPinjaman import ParameterPinjaman
from model.PengajuanPinjaman import PengajuanPinjaman
from model.User import User
from model.connectiondb import format_rupiah, format_tanggal
from ui.ag_dialog_batal_pengajuan import Ui_DialogBatalPengajuan
from ui.ag_dialog_detail_pengajuan import Ui_DialogDetailPengajuan
from ui.ag_dialog_profil_anggota import Ui_DialogProfilAnggota
from ui.ag_dialog_simulasi_angsuran import Ui_DialogSimulasiAngsuran
from ui.ag_dialog_tambah_pengajuan import Ui_DialogTambahPengajuan
from ui.ag_dialog_ubah_pengajuan import Ui_DialogUbahPengajuan


def hitung_simulasi_pinjaman(jumlah, bunga_persen, tenor):
    """Hitung simulasi angsuran flat: (angsuran_bln, total_bunga, total_bayar, jadwal)."""
    jumlah = float(jumlah or 0)
    bunga_persen = float(bunga_persen or 0)
    tenor = max(1, int(tenor or 1))

    pokok_bln = round(jumlah / tenor, 2)
    bunga_bln = round(jumlah * (bunga_persen / 100.0), 2)
    angsuran_bln = round(pokok_bln + bunga_bln, 2)
    total_bunga = round(bunga_bln * tenor, 2)
    total_bayar = round(jumlah + total_bunga, 2)

    jadwal = []
    sisa_pokok = jumlah
    for bln in range(1, tenor + 1):
        if bln == tenor:
            pokok_ke = round(sisa_pokok, 2)
            sisa_pokok = 0.0
        else:
            pokok_ke = pokok_bln
            sisa_pokok = max(0.0, round(sisa_pokok - pokok_ke, 2))
        total_ke = round(pokok_ke + bunga_bln, 2)
        jadwal.append((bln, pokok_ke, bunga_bln, total_ke, sisa_pokok))

    return angsuran_bln, total_bunga, total_bayar, jadwal


def _isi_combo_parameter(combo, selected_id=None):
    """Muat daftar parameter pinjaman aktif ke QComboBox."""
    combo.clear()
    daftar = ParameterPinjaman().get_aktif()
    idx_terpilih = 0
    for idx, p in enumerate(daftar):
        combo.addItem(p["nama_parameter"], p)
        if selected_id is not None and int(p["id_parameter"]) == int(selected_id):
            idx_terpilih = idx
    if daftar:
        combo.setCurrentIndex(idx_terpilih)
    return daftar


class DialogTambahPengajuan(QtWidgets.QDialog, Ui_DialogTambahPengajuan):
    """Dialog pengajuan pinjaman baru oleh anggota."""

    def __init__(self, id_anggota, prefill=None):
        super().__init__()
        self.setupUi(self)
        self.id_anggota = int(id_anggota)
        self.pengajuan_model = PengajuanPinjaman()

        self.dtTambahTanggal.setDate(QtCore.QDate.currentDate())
        prefill_param_id = prefill.get("id_parameter") if prefill else None
        _isi_combo_parameter(self.cmbTambahJenis, selected_id=prefill_param_id)
        param_awal = self.cmbTambahJenis.currentData()
        if param_awal:
            self.spnTambahTenor.setMaximum(int(param_awal["tenor_maks"]))

        if prefill:
            if "jumlah" in prefill:
                self.spnTambahJumlah.setValue(float(prefill["jumlah"]))
            if "tenor" in prefill:
                self.spnTambahTenor.setValue(int(prefill["tenor"]))

        self.cmbTambahJenis.currentIndexChanged.connect(self._on_jenis_berubah)
        self.spnTambahJumlah.valueChanged.connect(lambda _v: self.hitung_simulasi())
        self.spnTambahTenor.valueChanged.connect(lambda _v: self.hitung_simulasi())
        self.btnHitungSimulasiTambah.clicked.connect(self.buka_simulasi_angsuran)
        self.btnBatalTambah.clicked.connect(self.reject)
        self.btnKirimPengajuan.clicked.connect(self.kirim_pengajuan)

        self._on_jenis_berubah()

    def buka_simulasi_angsuran(self):
        """Buka dialog Simulasi Angsuran Pinjaman dengan parameter dari form pengajuan."""
        param = self.cmbTambahJenis.currentData()
        prefill = {
            "id_parameter": param["id_parameter"] if param else None,
            "jumlah": self.spnTambahJumlah.value(),
            "tenor": self.spnTambahTenor.value(),
        }
        dialog = DialogSimulasiAngsuran(prefill=prefill)
        if dialog.exec_() == QtWidgets.QDialog.Accepted and dialog.data_ajukan:
            data = dialog.data_ajukan
            if data.get("id_parameter") is not None:
                for i in range(self.cmbTambahJenis.count()):
                    p = self.cmbTambahJenis.itemData(i)
                    if p and int(p["id_parameter"]) == int(data["id_parameter"]):
                        self.cmbTambahJenis.setCurrentIndex(i)
                        break
            if "jumlah" in data:
                self.spnTambahJumlah.setValue(float(data["jumlah"]))
            if "tenor" in data:
                self.spnTambahTenor.setValue(int(data["tenor"]))
            self.hitung_simulasi()

    def _on_jenis_berubah(self):
        param = self.cmbTambahJenis.currentData()
        if param:
            self.txtTambahBunga.setText(f"{float(param['suku_bunga']):.2f} %")
            self.spnTambahTenor.setMaximum(int(param["tenor_maks"]))
        else:
            self.txtTambahBunga.setText("0.00 %")
        self.hitung_simulasi()

    def hitung_simulasi(self):
        param = self.cmbTambahJenis.currentData()
        bunga = float(param["suku_bunga"]) if param else 0.0
        jumlah = self.spnTambahJumlah.value()
        tenor = self.spnTambahTenor.value()
        angsuran_bln, _tb, total_bayar, _jadwal = hitung_simulasi_pinjaman(jumlah, bunga, tenor)
        self.txtTambahEstAngsuran.setText(format_rupiah(angsuran_bln))
        self.txtTambahEstTotal.setText(format_rupiah(total_bayar))
        return bunga, angsuran_bln, total_bayar

    def kirim_pengajuan(self):
        param = self.cmbTambahJenis.currentData()
        if not param:
            QtWidgets.QMessageBox.warning(self, "Error", "Belum ada jenis pinjaman aktif.")
            return

        keperluan = self.txtTambahKeperluan.toPlainText().strip()
        if not keperluan:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Keperluan pinjaman tidak boleh kosong!")
            return

        jumlah = self.spnTambahJumlah.value()
        tenor = self.spnTambahTenor.value()
        if tenor > int(param["tenor_maks"]):
            QtWidgets.QMessageBox.warning(
                self,
                "Validasi",
                f"Tenor maksimal untuk {param['nama_parameter']} adalah {param['tenor_maks']} bulan.",
            )
            return

        bunga, angsuran_bln, total_bayar = self.hitung_simulasi()
        tgl = self.dtTambahTanggal.date().toString("yyyy-MM-dd")

        try:
            self.pengajuan_model.insert_data(
                self.id_anggota,
                param["id_parameter"],
                tgl,
                jumlah,
                tenor,
                bunga,
                angsuran_bln,
                total_bayar,
                keperluan,
            )
            QtWidgets.QMessageBox.information(self, "Berhasil", "Pengajuan pinjaman berhasil dikirim.")
            self.accept()
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal mengirim pengajuan:\n{exc}")


class DialogUbahPengajuan(QtWidgets.QDialog, Ui_DialogUbahPengajuan):
    """Dialog ubah pengajuan pinjaman (khusus status menunggu)."""

    def __init__(self, pengajuan_data):
        super().__init__()
        self.setupUi(self)
        self.pengajuan_data = pengajuan_data
        self.pengajuan_model = PengajuanPinjaman()

        self.txtUbahId.setText(str(pengajuan_data.get("kode_pengajuan", "")))
        self.txtUbahTanggal.setText(format_tanggal(pengajuan_data.get("tanggal_pengajuan")))
        _isi_combo_parameter(self.cmbUbahJenis, selected_id=pengajuan_data.get("id_parameter"))
        param_awal = self.cmbUbahJenis.currentData()
        if param_awal:
            self.spnUbahTenor.setMaximum(int(param_awal["tenor_maks"]))

        self.spnUbahJumlah.setValue(float(pengajuan_data.get("jumlah") or 100000))
        self.spnUbahTenor.setValue(int(pengajuan_data.get("tenor") or 1))
        self.txtUbahKeperluan.setPlainText(str(pengajuan_data.get("keperluan") or ""))

        self.cmbUbahJenis.currentIndexChanged.connect(self._on_jenis_berubah)
        self.spnUbahJumlah.valueChanged.connect(lambda _v: self.hitung_simulasi())
        self.spnUbahTenor.valueChanged.connect(lambda _v: self.hitung_simulasi())
        self.btnHitungUlangPengajuan.clicked.connect(self.hitung_simulasi)
        self.btnBatalUbah.clicked.connect(self.reject)
        self.btnSimpanUbah.clicked.connect(self.simpan_perubahan)

        self._on_jenis_berubah()

    def _on_jenis_berubah(self):
        param = self.cmbUbahJenis.currentData()
        if param:
            self.txtUbahBunga.setText(f"{float(param['suku_bunga']):.2f} %")
            self.spnUbahTenor.setMaximum(int(param["tenor_maks"]))
        self.hitung_simulasi()

    def hitung_simulasi(self):
        param = self.cmbUbahJenis.currentData()
        bunga = float(param["suku_bunga"]) if param else float(self.pengajuan_data.get("suku_bunga") or 0)
        jumlah = self.spnUbahJumlah.value()
        tenor = self.spnUbahTenor.value()
        angsuran_bln, _tb, total_bayar, _jadwal = hitung_simulasi_pinjaman(jumlah, bunga, tenor)
        self.txtUbahEstAngsuran.setText(format_rupiah(angsuran_bln))
        self.txtUbahEstTotal.setText(format_rupiah(total_bayar))
        return bunga, angsuran_bln, total_bayar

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


class DialogDetailPengajuan(QtWidgets.QDialog, Ui_DialogDetailPengajuan):
    """Dialog detail pengajuan & hasil verifikasi."""

    def __init__(self, pengajuan_data):
        super().__init__()
        self.setupUi(self)
        self.txtDetId.setText(str(pengajuan_data.get("kode_pengajuan", "-")))
        self.txtDetTanggal.setText(format_tanggal(pengajuan_data.get("tanggal_pengajuan")))
        self.txtDetJenis.setText(str(pengajuan_data.get("nama_parameter", "-")))
        self.txtDetJumlah.setText(format_rupiah(pengajuan_data.get("jumlah")))
        self.txtDetTenorBunga.setText(
            f"{pengajuan_data.get('tenor', 0)} bulan • {float(pengajuan_data.get('suku_bunga') or 0):.2f}% / bln"
        )
        self.txtDetAngsuran.setText(format_rupiah(pengajuan_data.get("est_angsuran")))
        self.txtDetKeperluan.setPlainText(str(pengajuan_data.get("keperluan") or "-"))

        status = str(pengajuan_data.get("status") or "-").capitalize()
        self.txtDetStatus.setText(status)
        self.txtDetTglVerif.setText(format_tanggal(pengajuan_data.get("tanggal_verifikasi")))

        catatan = pengajuan_data.get("catatan_petugas")
        if not catatan and pengajuan_data.get("status") == "dibatalkan":
            catatan = pengajuan_data.get("alasan_batal")
        self.txtDetCatatan.setPlainText(str(catatan or "-"))

        self.btnTutupDetailPengajuan.clicked.connect(self.accept)


class DialogBatalPengajuan(QtWidgets.QDialog, Ui_DialogBatalPengajuan):
    """Dialog konfirmasi pembatalan pengajuan pinjaman."""

    def __init__(self, pengajuan_data):
        super().__init__()
        self.setupUi(self)
        self.pengajuan_data = pengajuan_data
        self.pengajuan_model = PengajuanPinjaman()

        self.txtBatalId.setText(str(pengajuan_data.get("kode_pengajuan", "-")))
        self.txtBatalJumlah.setText(format_rupiah(pengajuan_data.get("jumlah")))

        self.btnKembaliBatal.clicked.connect(self.reject)
        self.btnKonfirmasiBatal.clicked.connect(self.konfirmasi_batal)

    def konfirmasi_batal(self):
        alasan = self.txtBatalAlasan.toPlainText().strip()
        try:
            self.pengajuan_model.batalkan_data(self.pengajuan_data["id_pengajuan"], alasan)
            QtWidgets.QMessageBox.information(self, "Berhasil", "Pengajuan pinjaman telah dibatalkan.")
            self.accept()
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Error", f"Gagal membatalkan pengajuan:\n{exc}")


class DialogProfilAnggota(QtWidgets.QDialog, Ui_DialogProfilAnggota):
    """Dialog profil anggota dan ubah password."""

    def __init__(self, anggota_data):
        super().__init__()
        self.setupUi(self)
        self.anggota_data = anggota_data
        self.user_model = User()

        self.txtPassLama.setEchoMode(QtWidgets.QLineEdit.Password)
        self.txtPassBaru.setEchoMode(QtWidgets.QLineEdit.Password)
        self.txtPassKonfirmasi.setEchoMode(QtWidgets.QLineEdit.Password)

        self.txtProfilId.setText(str(anggota_data.get("kode_anggota", "-")))
        self.txtProfilNama.setText(str(anggota_data.get("nama_lengkap", "-")))
        self.txtProfilNik.setText(str(anggota_data.get("nik", "-")))
        self.txtProfilTelp.setText(str(anggota_data.get("no_hp", "-")))
        self.txtProfilAlamat.setPlainText(str(anggota_data.get("alamat") or "-"))
        self.txtProfilStatus.setText(str(anggota_data.get("status", "-")).capitalize())

        self.btnTutupProfil.clicked.connect(self.reject)
        self.btnSimpanPassword.clicked.connect(self.simpan_password)

    def simpan_password(self):
        lama = self.txtPassLama.text()
        baru = self.txtPassBaru.text()
        konf = self.txtPassKonfirmasi.text()

        if not lama or not baru or not konf:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Lengkapi semua field password!")
            return
        if len(baru) < 4:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Password baru minimal 4 karakter.")
            return
        if baru != konf:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Konfirmasi password baru tidak cocok!")
            return

        try:
            self.user_model.ubah_password(self.anggota_data["id_user"], lama, baru)
            QtWidgets.QMessageBox.information(self, "Berhasil", "Password berhasil diubah.")
            self.txtPassLama.clear()
            self.txtPassBaru.clear()
            self.txtPassKonfirmasi.clear()
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal", str(exc))


class DialogSimulasiAngsuran(QtWidgets.QDialog, Ui_DialogSimulasiAngsuran):
    """Dialog kalkulator simulasi angsuran pinjaman."""

    def __init__(self, prefill=None):
        super().__init__()
        self.setupUi(self)
        self.data_ajukan = None

        prefill_param_id = prefill.get("id_parameter") if prefill else None
        _isi_combo_parameter(self.cmbSimJenis, selected_id=prefill_param_id)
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

    def _on_jenis_berubah(self):
        param = self.cmbSimJenis.currentData()
        if param:
            self.spnSimBunga.setValue(float(param["suku_bunga"]))
            self.spnSimTenor.setMaximum(int(param["tenor_maks"]))
        self.hitung()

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
                    item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                else:
                    item.setTextAlignment(QtCore.Qt.AlignCenter)
                self.tblSimulasiAngsuran.setItem(row, col, item)

    def reset_simulasi(self):
        if self.cmbSimJenis.count() > 0:
            self.cmbSimJenis.setCurrentIndex(0)
        self.spnSimNominal.setValue(5000000.0)
        self.spnSimTenor.setValue(12)
        self._on_jenis_berubah()

    def ajukan_dari_simulasi(self):
        param = self.cmbSimJenis.currentData()
        self.data_ajukan = {
            "id_parameter": param["id_parameter"] if param else None,
            "jumlah": self.spnSimNominal.value(),
            "tenor": self.spnSimTenor.value(),
        }
        self.accept()
