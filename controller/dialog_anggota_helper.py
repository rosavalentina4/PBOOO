from PyQt5 import QtWidgets

from model.ParameterPinjaman import ParameterPinjaman


# Menghitung rincian simulasi angsuran pinjaman sistem bunga flat
#Hitung simulasi angsuran flat: (angsuran_bln, total_bunga, total_bayar, jadwal).
def hitung_simulasi_pinjaman(jumlah, bunga_persen, tenor):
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


# Mengisi daftar pilihan parameter pinjaman aktif ke dalam QComboBox
#Muat daftar parameter pinjaman aktif ke QComboBox dan pilih item sesuai selected_id.
def isi_combo_parameter(combo, selected_id=None):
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


# Membuka dialog simulasi angsuran dan menerapkan hasilnya ke form pengajuan
#Buka DialogSimulasiAngsuran dengan nilai awal dari form, lalu terapkan jika user memilih Ajukan.
def buka_simulasi_untuk_form(cmb_jenis, spn_jumlah, spn_tenor, hitung_callback):
    from controller.dialog_simulasi_angsuran import DialogSimulasiAngsuran

    param = cmb_jenis.currentData()
    prefill = {
        "id_parameter": param["id_parameter"] if param else None,
        "jumlah": spn_jumlah.value(),
        "tenor": spn_tenor.value(),
    }
    dialog = DialogSimulasiAngsuran(prefill=prefill)
    if dialog.exec_() == QtWidgets.QDialog.Accepted and dialog.data_ajukan:
        data = dialog.data_ajukan
        if data.get("id_parameter") is not None:
            for i in range(cmb_jenis.count()):
                p = cmb_jenis.itemData(i)
                if p and int(p["id_parameter"]) == int(data["id_parameter"]):
                    cmb_jenis.setCurrentIndex(i)
                    break
        if "jumlah" in data:
            spn_jumlah.setValue(float(data["jumlah"]))
        if "tenor" in data:
            spn_tenor.setValue(int(data["tenor"]))
        hitung_callback()
