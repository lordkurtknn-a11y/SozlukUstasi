"""
Ana menü sayfası - SÖZLÜK USTASI
HomePage(QWidget) – 6 ana bölüm kartı ve kelime veri durumu.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCursor, QFont
from PyQt6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget,
)

from ui.theme import ThemeManager


class ClickableCard(QFrame):
    """Hover efekti ve tıklama desteği olan ana menü kartı."""

    def __init__(self, icon: str, title: str, description: str, callback, parent=None):
        super().__init__(parent)
        self.callback = callback
        self._hovered = False
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(150, 112)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.icon_label = QLabel(icon)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setFont(QFont("Segoe UI Emoji", 24))
        layout.addWidget(self.icon_label)

        self.title_label = QLabel(title)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        layout.addWidget(self.title_label)

        self.desc_label = QLabel(description)
        self.desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.desc_label.setWordWrap(True)
        self.desc_label.setFont(QFont("Segoe UI", 9))
        layout.addWidget(self.desc_label)

        self.refresh_theme()

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        bg = t["card_hover"] if self._hovered else t["bg_card"]
        border = t["accent"] if self._hovered else t["border"]
        self.setStyleSheet(
            f"QFrame {{ background-color: {bg}; border: 1.5px solid {border}; border-radius: 14px; }}"
        )
        self.title_label.setStyleSheet(f"color: {t['text_primary']}; background: transparent; border: none;")
        self.desc_label.setStyleSheet(f"color: {t['text_secondary']}; background: transparent; border: none;")
        self.icon_label.setStyleSheet("background: transparent; border: none;")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.callback:
            self.callback()
        super().mousePressEvent(event)

    def enterEvent(self, event):
        self._hovered = True
        self.refresh_theme()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.refresh_theme()
        super().leaveEvent(event)


class HomePage(QWidget):
    """Ana menü sayfası."""

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._cards: list[ClickableCard] = []
        self._build_ui()
        self.refresh_theme()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(40, 32, 40, 24)
        root.setSpacing(0)

        # ---- Üst başlık ----
        header = QVBoxLayout()
        header.setSpacing(6)
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.title_label = QLabel("📚 SÖZLÜK USTASI")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        header.addWidget(self.title_label)

        self.subtitle_label = QLabel(
            "TDK Güncel Türkçe Sözlük Kaynaklı Türkçe Kelime ve Yazım Bilgi Yarışması"
        )
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_label.setFont(QFont("Segoe UI", 12))
        self.subtitle_label.setWordWrap(True)
        header.addWidget(self.subtitle_label)

        root.addLayout(header)
        root.addSpacing(26)

        # ---- Satır 1: 4 Temel Yarışma Modu ----
        row1_cards = [
            ("🎯", "Kelimenin Anlamı", "Zorlu kelimelerin TDK anlamını bulun.", lambda: self.main_window.show_quiz_setup("anlam")),
            ("✍️", "Doğru Yazılış", "TDK imla kurallarına göre doğru yazımı seçin.", lambda: self.main_window.show_quiz_setup("yazim")),
            ("🔀", "Bitişik mi Ayrı mı?", "Birçok mu bir çok mu? Doğru yazımı seçin.", lambda: self.main_window.show_quiz_setup("bitisik")),
            ("🇹🇷", "Türkçe Karşılık", "Yabancı kelimelerin TDK Türkçe karşılığını bulun.", lambda: self.main_window.show_quiz_setup("karsilik")),
        ]

        # ---- Satır 2: 4 Özel Mod ----
        row2_cards = [
            ("🔄", "Eş / Zıt Anlam", "Kelimelerin eş ve zıt anlamlılarını eşleştirin.", lambda: self.main_window.show_quiz_setup("es_zit")),
            ("💬", "Deyim & Atasözü", "Deyim ve atasözlerinin gerçek anlamını bilin.", lambda: self.main_window.show_quiz_setup("deyim")),
            ("🎲", "Karışık Mod", "Tüm soru türlerinden karma yarışma oynayın.", lambda: self.main_window.show_quiz_setup("karisik")),
            ("🔥", "Maraton (Tek Hak)", "Yanlış yapana kadar kesintisiz rekor koşusu!", lambda: self.main_window.show_quiz("maraton", None, 80)),
        ]

        # ---- Satır 3: 5 Araç ve Takip Kartı ----
        row3_cards = [
            ("🔁", "Yanlış Defterim", "Hatalı kelimelerinizi tekrar edip temizleyin.", lambda: self.main_window.show_quiz_setup("yanlis_tekrar")),
            ("📖", "Öğrenme Modu", "Süresiz kelime ve telaffuz inceleme.", lambda: self.main_window.show_learning()),
            ("📊", "İstatistikler", "Grafikler, geçmiş ve liderlik tablosu.", lambda: self.main_window.show_statistics()),
            ("🏆", "Başarılar", "Rozetler ve hedefler.", lambda: self.main_window.show_achievements()),
            ("⚙️", "Ayarlar", "Oyuncu adı, tema, ses ve süre.", lambda: self.main_window.show_settings()),
        ]

        cards_col = QVBoxLayout()
        cards_col.setSpacing(12)
        for group in (row1_cards, row2_cards, row3_cards):
            h = QHBoxLayout()
            h.setSpacing(12)
            for icon, title_text, desc, cb in group:
                card = ClickableCard(icon, title_text, desc, cb, self)
                self._cards.append(card)
                h.addWidget(card)
            cards_col.addLayout(h, stretch=1)

        root.addLayout(cards_col, stretch=1)
        root.addSpacing(18)

        # ---- Alt bilgi çubuğu ----
        footer = QHBoxLayout()
        self.word_count_label = QLabel("Sözlükte 0 kelime hazır")
        self.word_count_label.setFont(QFont("Segoe UI", 10))
        self.source_badge = QLabel("TDK Kaynaklı Çevrimdışı Sözlük (SQLite + JSON)")
        self.source_badge.setFont(QFont("Segoe UI", 10))
        footer.addWidget(self.word_count_label)
        footer.addStretch()
        footer.addWidget(self.source_badge)
        root.addLayout(footer)

    def update_word_count(self, total: int, counts: dict | None = None):
        self.word_count_label.setText(f"Toplam {total} TDK kelimesi hazır")

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        self.title_label.setStyleSheet(f"color: {t['accent']}; background: transparent;")
        self.subtitle_label.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
        self.word_count_label.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
        self.source_badge.setStyleSheet(
            f"color: {t['badge_fg']}; background-color: {t['badge_bg']}; "
            f"border-radius: 6px; padding: 4px 10px;"
        )
        for card in self._cards:
            card.refresh_theme()
