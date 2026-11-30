"""
SÖZLÜK USTASI - Ana Giriş Noktası
Türk Dil Kurumu (TDK) Güncel Türkçe Sözlük kaynaklı masaüstü kelime bilgi yarışması.
"""

import logging
import os
import sys

# Proje kök dizinini Python yoluna ekle
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont

from ui.main_window import MainWindow


def configure_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def main():
    configure_logging()
    app = QApplication(sys.argv)
    app.setApplicationName("SÖZLÜK USTASI")
    app.setOrganizationName("SozlukUstasi")
    app.setFont(QFont("Segoe UI", 10))

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
