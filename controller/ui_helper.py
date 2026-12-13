import html

from PyQt5 import QtCore, QtGui, QtWidgets

_STATUS_STYLE = {
    "disetujui": ("#DCFCE7", "#166534"),
    "lunas": ("#DCFCE7", "#166534"),
    "aktif": ("#DCFCE7", "#166534"),
    "tercatat": ("#DCFCE7", "#166534"),
    "valid": ("#DCFCE7", "#166534"),
    "selesai": ("#DCFCE7", "#166534"),
    "menunggu": ("#FEF9C3", "#854D0E"),
    "menunggu verifikasi": ("#FEF9C3", "#854D0E"),
    "belum lunas": ("#FEF9C3", "#854D0E"),
    "belum bayar": ("#FEF9C3", "#854D0E"),
    "pending": ("#FEF9C3", "#854D0E"),
    "ditolak": ("#FEE2E2", "#991B1B"),
    "terlambat": ("#FEE2E2", "#991B1B"),
    "nonaktif": ("#FEE2E2", "#991B1B"),
    "dibatalkan": ("#FEE2E2", "#991B1B"),
    "batal": ("#FEE2E2", "#991B1B"),
}


# Tampilkan dialog detail informasi dengan tabel HTML rapi
#Tampilkan QMessageBox informasi dengan tata letak tabel HTML yang rapi.
def tampilkan_pesan_detail(parent, judul, rows):
    trs = []
    for label, nilai in rows:
        trs.append(
            "<tr>"
            f"<td style='padding:5px 14px 5px 0; white-space:nowrap; font-weight:600; color:#1E2D2B;'>{html.escape(str(label))}</td>"
            "<td style='padding:5px 10px 5px 0; white-space:nowrap; color:#1E2D2B;'>:</td>"
            f"<td style='padding:5px 0; color:#1E2D2B;'>{html.escape(str(nilai))}</td>"
            "</tr>"
        )
    konten = f"<table cellspacing='0' cellpadding='0' style='font-size:15px;'>{''.join(trs)}</table>"

    box = QtWidgets.QMessageBox(parent)
    box.setIcon(QtWidgets.QMessageBox.Information)
    box.setWindowTitle(judul)
    box.setTextFormat(QtCore.Qt.RichText)
    box.setText(konten)
    box.setStandardButtons(QtWidgets.QMessageBox.Ok)
    box.setStyleSheet(
        "QMessageBox { font-size: 15px; } "
        "QMessageBox QLabel { font-size: 15px; } "
        "QMessageBox QPushButton { font-size: 14px; min-width: 80px; padding: 6px 16px; }"
    )
    box.exec_()


# Beri warna latar belakang dan teks pada sel kolom status
#Terapkan warna latar belakang dan teks pada item kolom status.
def terapkan_warna_status(item, status_text):
    kunci = str(status_text or "").strip().lower().replace("_", " ")
    item.setTextAlignment(QtCore.Qt.AlignCenter)
    pasangan = _STATUS_STYLE.get(kunci)
    if not pasangan:
        return
    bg_hex, fg_hex = pasangan
    item.setBackground(QtGui.QBrush(QtGui.QColor(bg_hex)))
    item.setForeground(QtGui.QBrush(QtGui.QColor(fg_hex)))
    font = item.font()
    font.setBold(True)
    item.setFont(font)
