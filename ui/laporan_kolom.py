# -*- coding: utf-8 -*-
"""Kolom tabel laporan yang berubah mengikuti "Tipe Laporan".

File ini terpisah dari laporan.py / admin_main.py supaya tidak hilang
saat file .py digenerate ulang dari .ui (pyuic5). Setelah generate ulang,
tambahkan lagi 2 baris ini di akhir setupUi (setelah connectSlotsByName):

    from laporan_kolom import pasang_kolom_laporan
    pasang_kolom_laporan(self)

Urutan KOLOM_LAPORAN harus sama dengan urutan item di cmbTipeLaporan:
0 Anggota | 1 Simpanan | 2 Pinjaman | 3 Angsuran
Untuk MENGGANTI NAMA KOLOM atau menambah/mengurangi kolom, cukup edit
daftar KOLOM_LAPORAN di bawah (jumlah kolom boleh beda antar tipe).

Karena tombol "Tampilkan" sudah tidak ada, data dimuat otomatis saat tipe
laporan atau tanggal berubah. Beri fungsi pemuat data Anda sendiri:

    pasang_kolom_laporan(self, muat_data=fungsi_muat)   # fungsi_muat() tanpa argumen
"""
KOLOM_LAPORAN = {
    0: ["No", "Tgl Daftar", "ID Anggota", "Nama Anggota", "NIK", "No. HP", "Saldo", "Status"],
    1: ["No", "Tanggal", "ID Transaksi", "Nama Anggota", "Jenis", "Nominal", "Saldo Akhir", "Petugas"],
    2: ["No", "Tgl Pengajuan", "ID Pinjaman", "Nama Anggota", "Nominal", "Tenor", "Bunga (%)", "Status"],
    3: ["No", "Jatuh Tempo", "ID Angsuran", "Nama Anggota", "Angsuran Ke-", "Total", "Denda", "Status"],
}

# Kolom yang berisi angka (untuk perataan kanan saat mengisi data)
KOLOM_ANGKA = {
    0: {"Saldo"},
    1: {"Nominal", "Saldo Akhir"},
    2: {"Nominal", "Tenor", "Bunga (%)"},
    3: {"Angsuran Ke-", "Total", "Denda"},
}


def kolom_aktif(ui):
    """Judul kolom tipe laporan yang sedang dipilih (pakai juga untuk
    ekspor Excel / PDF)."""
    return KOLOM_LAPORAN.get(ui.cmbTipeLaporan.currentIndex(), KOLOM_LAPORAN[0])


def ganti_kolom_laporan(ui, index=None):
    """Ganti jumlah & judul kolom tblLaporan, kosongkan baris lama,
    lalu panggil pemuat data (kalau ada)."""
    if index is None or index < 0:
        index = ui.cmbTipeLaporan.currentIndex()
    cols = KOLOM_LAPORAN.get(index, KOLOM_LAPORAN[0])
    tbl = ui.tblLaporan
    tbl.setRowCount(0)
    tbl.setColumnCount(len(cols))
    tbl.setHorizontalHeaderLabels(cols)
    tbl.horizontalHeader().setStretchLastSection(True)
    ui.kolom_angka_laporan = KOLOM_ANGKA.get(index, set())
    if getattr(ui, "muat_data_laporan", None):
        ui.muat_data_laporan()


# Hubungkan kolom dinamis tabel laporan
def pasang_kolom_laporan(ui, muat_data=None):
    ui.muat_data_laporan = muat_data
    ui.cmbTipeLaporan.currentIndexChanged.connect(
        lambda i: ganti_kolom_laporan(ui, i))
    if muat_data:
        ui.dateDari.dateChanged.connect(lambda _d: muat_data())
        ui.dateSampai.dateChanged.connect(lambda _d: muat_data())
    ganti_kolom_laporan(ui)
