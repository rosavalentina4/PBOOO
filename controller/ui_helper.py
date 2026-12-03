import html

from PyQt5 import QtCore, QtWidgets


def tampilkan_pesan_detail(parent, judul, rows):
    """Tampilkan QMessageBox informasi dengan tata letak tabel HTML yang rapi."""
    trs = []
    for label, nilai in rows:
        trs.append(
            "<tr>"
            f"<td style='padding:3px 12px 3px 0; white-space:nowrap; font-weight:600; color:#1E2D2B;'>{html.escape(str(label))}</td>"
            "<td style='padding:3px 8px 3px 0; white-space:nowrap; color:#1E2D2B;'>:</td>"
            f"<td style='padding:3px 0; color:#1E2D2B;'>{html.escape(str(nilai))}</td>"
            "</tr>"
        )
    konten = f"<table cellspacing='0' cellpadding='0' style='font-size:13px;'>{''.join(trs)}</table>"

    box = QtWidgets.QMessageBox(parent)
    box.setIcon(QtWidgets.QMessageBox.Information)
    box.setWindowTitle(judul)
    box.setTextFormat(QtCore.Qt.RichText)
    box.setText(konten)
    box.setStandardButtons(QtWidgets.QMessageBox.Ok)
    box.exec_()
