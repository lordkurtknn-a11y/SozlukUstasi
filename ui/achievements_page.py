"""
Başarılar sayfası - SÖZLÜK USTASI
AchievementsPage(QWidget) – kazanılan ve kilitli rozetleri listeler.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from ui.theme import ThemeManager


ACHIEVEMENTS_DEF = [
    {"id": "kelime_merakli", "icon": "🎓", "name": "Kelime Meraklısı", "description": "Toplam 10 doğru cevap ver"},
    {"id": "kelime_avci", "icon": "🎯", "name": "Kelime Avcısı", "description": "Toplam 50 doğru cevap ver"},
    {"id": "sozluk_usta", "icon": "📚", "name": "Sözlük Ustası", "description": "Toplam 100 doğru cevap ver"},
    {"id": "turkce_uzman", "icon": "🌟", "name": "Türkçe Uzmanı", "description": "Toplam 500 doğru cevap ver"},
    {"id": "hizli_dusunen", "icon": "⚡", "name": "Hızlı Düşünen", "description": "Bir yarışmada süre bitmeden 10 soruyu doğru cevapla"},
    {"id": "kusursuz_yarisma", "icon": "💎", "name": "Kusursuz Yarışmacı", "description": "Bir yarışmayı hiç yanlış yapmadan tamamla"},
    {"id": "seri_usta", "icon": "🔥", "name": "Seri Ustası", "description": "Arka arkaya 10 doğru cevap ver"},
]


class AchievementCard(QFrame):
    """Tek bir başarı rozeti kartı."""

    def __init__(self, achievement_def: dict, earned_at: str | None = None, parent=None):
        super().__init__(parent)
        self._earned = earned_at is not None
        self._earned_at = earned_at or ""
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(170)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.icon_lbl = QLabel(achievement_def["icon"] if self._earned else "🔒")
        self.icon_lbl.setFont(QFont("Segoe UI Emoji", 28))
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.name_lbl = QLabel(achievement_def["name"])
        self.name_lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_lbl.setWordWrap(True)

        self.desc_lbl = QLabel(achievement_def["description"])
        self.desc_lbl.setFont(QFont("Segoe UI", 10))
        self.desc_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.desc_lbl.setWordWrap(True)

        status_text = f"✅ Kazanıldı ({self._earned_at})" if self._earned else "Henüz kazanılmadı"
        self.status_lbl = QLabel(status_text)
        self.status_lbl.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(self.icon_lbl)
        layout.addWidget(self.name_lbl)
        layout.addWidget(self.desc_lbl)
        layout.addWidget(self.status_lbl)
        self.refresh_theme()

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        if self._earned:
            self.setStyleSheet(
                f"QFrame {{ background-color: {t['bg_card']}; border: 2px solid {t['warning']}; border-radius: 14px; }}"
            )
            self.name_lbl.setStyleSheet(f"color: {t['accent']}; background: transparent; border: none;")
            self.desc_lbl.setStyleSheet(f"color: {t['text_primary']}; background: transparent; border: none;")
            self.status_lbl.setStyleSheet(f"color: {t['success']}; background: transparent; border: none;")
        else:
            self.setStyleSheet(
                f"QFrame {{ background-color: {t['bg_surface']}; border: 1px solid {t['border']}; border-radius: 14px; }}"
            )
            self.name_lbl.setStyleSheet(f"color: {t['text_secondary']}; background: transparent; border: none;")
            self.desc_lbl.setStyleSheet(f"color: {t['text_secondary']}; background: transparent; border: none;")
            self.status_lbl.setStyleSheet(f"color: {t['text_secondary']}; background: transparent; border: none;")
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")


class AchievementsPage(QWidget):
    """Başarı rozetleri sayfası."""

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._cards: list[AchievementCard] = []
        self._build_ui()
        self.refresh_theme()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 20, 28, 20)
        root.setSpacing(14)

        header = QHBoxLayout()
        self.back_btn = QPushButton("← Ana Menü")
        self.back_btn.setFixedWidth(120)
        self.back_btn.clicked.connect(self.main_window.show_home)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.title_lbl = QLabel("🏆 Başarılar")
        self.title_lbl.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        self.title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.subtitle_lbl = QLabel("0 / 7 kazanıldı")
        self.subtitle_lbl.setFont(QFont("Segoe UI", 11))
        self.subtitle_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title_col.addWidget(self.title_lbl)
        title_col.addWidget(self.subtitle_lbl)

        spacer = QWidget()
        spacer.setFixedWidth(120)

        header.addWidget(self.back_btn)
        header.addStretch()
        header.addLayout(title_col)
        header.addStretch()
        header.addWidget(spacer)
        root.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setSpacing(14)
        self.grid_layout.setContentsMargins(4, 4, 4, 4)

        scroll.setWidget(self.grid_container)
        root.addWidget(scroll, stretch=1)

    def refresh(self):
        earned_rows = self.main_window.db.get_achievements()
        earned_map = {r["achievement_id"]: r["earned_at"] for r in earned_rows}

        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item and item.widget():
                item.widget().deleteLater()
        self._cards.clear()

        earned_count = 0
        for idx, ach_def in enumerate(ACHIEVEMENTS_DEF):
            earned_at = earned_map.get(ach_def["id"])
            if earned_at:
                earned_count += 1
            card = AchievementCard(ach_def, earned_at=earned_at)
            self._cards.append(card)
            row, col = divmod(idx, 3)
            self.grid_layout.addWidget(card, row, col)

        self.subtitle_lbl.setText(f"{earned_count} / {len(ACHIEVEMENTS_DEF)} başarı kazanıldı")

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        self.title_lbl.setStyleSheet(f"color: {t['warning']}; background: transparent;")
        self.subtitle_lbl.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
        for card in self._cards:
            card.refresh_theme()
