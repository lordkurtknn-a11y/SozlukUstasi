"""
Öğrenme modu sayfası - SÖZLÜK USTASI
LearningPage(QWidget) – süre sınırı olmadan, rastgele ve tekrarsız kelime inceleme.
"""

import random

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
    QVBoxLayout, QWidget,
)

from ui.theme import ThemeManager


class _ChipRow(QWidget):
    """Eş anlamlı kelimeleri rozet olarak gösteren satır."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._chips: list[QLabel] = []
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(8)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

    def set_chips(self, words: list[str]):
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._chips.clear()

        if not words:
            lbl = QLabel("Kayıtlı eş anlamlı bulunmuyor")
            self._chips.append(lbl)
            self._layout.addWidget(lbl)
        else:
            for w in words:
                chip = QLabel(w)
                chip.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
                self._chips.append(chip)
                self._layout.addWidget(chip)

        self._layout.addStretch()
        self.refresh_theme(has_chips=bool(words))

    def refresh_theme(self, has_chips: bool = True):
        t = ThemeManager.get_theme()
        for chip in self._chips:
            if not has_chips:
                chip.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
            else:
                chip.setStyleSheet(
                    f"QLabel {{ background-color: {t['badge_bg']}; color: {t['badge_fg']}; "
                    f"border: 1px solid {t['border']}; border-radius: 12px; padding: 4px 12px; }}"
                )


class LearningPage(QWidget):
    """Süre sınırsız TDK kelime öğrenme modu."""

    DIFF_MAP = {"Tümü": None, "Kolay": "kolay", "Orta": "orta", "Zor": "zor"}
    DIFF_LABELS = {"kolay": "🟢 Kolay", "orta": "🟡 Orta", "zor": "🔴 Zor"}

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._words: list[dict] = []
        self._index: int = 0
        self._build_ui()
        self.refresh_theme()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 22, 32, 22)
        root.setSpacing(14)

        # ---- Üst çubuk ----
        top = QHBoxLayout()
        top.setSpacing(12)

        self.btn_back = QPushButton("← Ana Menü")
        self.btn_back.setFixedWidth(120)
        self.btn_back.clicked.connect(self.main_window.show_home)

        self.lbl_heading = QLabel("📖 Öğrenme Modu")
        self.lbl_heading.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))

        top.addWidget(self.btn_back)
        top.addWidget(self.lbl_heading)
        top.addStretch()
        root.addLayout(top)

        # ---- Ana Kelime Kartı ----
        self.card = QFrame()
        self.card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        cl = QVBoxLayout(self.card)
        cl.setContentsMargins(32, 26, 32, 26)
        cl.setSpacing(14)

        # Kelime + Sayaç + Zorluk Rozeti
        title_row = QHBoxLayout()
        self.lbl_word = QLabel("—")
        self.lbl_word.setFont(QFont("Segoe UI", 32, QFont.Weight.Bold))
        self.lbl_word.setWordWrap(True)

        self.lbl_diff_badge = QLabel("")
        self.lbl_diff_badge.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))

        self.lbl_counter = QLabel("0 / 0")
        self.lbl_counter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))

        title_row.addWidget(self.lbl_word, stretch=1)
        title_row.addWidget(self.lbl_counter)
        cl.addLayout(title_row)

        # Kelime Türü & Köken Satırı
        meta_row = QHBoxLayout()
        meta_row.setSpacing(10)
        self.lbl_type = QLabel("")
        self.lbl_type.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.lbl_origin = QLabel("")
        self.lbl_origin.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        meta_row.addWidget(self.lbl_type)
        meta_row.addWidget(self.lbl_origin)
        meta_row.addStretch()
        cl.addLayout(meta_row)

        # Anlam
        self.lbl_meaning_title = QLabel("TDK Sözlük Anlamı")
        self.lbl_meaning_title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        cl.addWidget(self.lbl_meaning_title)

        self.lbl_meaning = QLabel("")
        self.lbl_meaning.setFont(QFont("Segoe UI", 15))
        self.lbl_meaning.setWordWrap(True)
        cl.addWidget(self.lbl_meaning)

        # Örnek Cümle
        self.example_frame = QFrame()
        el = QVBoxLayout(self.example_frame)
        el.setContentsMargins(16, 12, 16, 12)
        el.setSpacing(4)
        self.lbl_example_title = QLabel("Örnek Cümle")
        self.lbl_example_title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.lbl_example = QLabel("")
        self.lbl_example.setFont(QFont("Segoe UI", 12))
        self.lbl_example.setWordWrap(True)
        el.addWidget(self.lbl_example_title)
        el.addWidget(self.lbl_example)
        cl.addWidget(self.example_frame)

        # Eş Anlamlılar
        self.lbl_syn_title = QLabel("Eş Anlamlıları")
        self.lbl_syn_title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        cl.addWidget(self.lbl_syn_title)

        self.chip_row = _ChipRow()
        cl.addWidget(self.chip_row)
        cl.addStretch()

        root.addWidget(self.card, stretch=1)

        # ---- Navigasyon Butonları ----
        nav = QHBoxLayout()
        nav.setSpacing(12)

        self.btn_prev = QPushButton("◀  Önceki Kelime")
        self.btn_prev.setMinimumHeight(44)
        self.btn_prev.clicked.connect(self.prev_word)

        self.btn_speak = QPushButton("🔊  Sesli Dinle")
        self.btn_speak.setMinimumHeight(44)
        self.btn_speak.clicked.connect(self._speak_current)

        self.btn_shuffle = QPushButton("🔀  Karıştır (Tekrarsız)")
        self.btn_shuffle.setMinimumHeight(44)
        self.btn_shuffle.clicked.connect(self.refresh)

        self.btn_next = QPushButton("Sonraki Kelime  ▶")
        self.btn_next.setMinimumHeight(44)
        self.btn_next.clicked.connect(self.next_word)

        nav.addWidget(self.btn_prev)
        nav.addWidget(self.btn_speak)
        nav.addWidget(self.btn_shuffle)
        nav.addWidget(self.btn_next)
        root.addLayout(nav)

    def refresh(self):
        self._words = self.main_window.word_manager.get_learning_words(difficulty=None, limit=400)
        random.shuffle(self._words)
        self._index = 0
        self._show_word(0)

    def _show_word(self, index: int):
        if not self._words:
            self.lbl_word.setText("Kelime bulunamadı")
            self.lbl_meaning.setText("")
            self.lbl_origin.setText("")
            self.lbl_type.setText("")
            self.lbl_diff_badge.setText("")
            self.lbl_example.setText("")
            self.lbl_counter.setText("0 / 0")
            self.chip_row.set_chips([])
            self._update_nav_buttons()
            return

        self._index = max(0, min(index, len(self._words) - 1))
        w = self._words[self._index]

        self.lbl_word.setText(w.get("word", "?"))
        self.lbl_type.setText(f"Tür: {w.get('word_type') or '—'}")
        self.lbl_origin.setText(f"Köken: {w.get('origin') or '—'}")
        self.lbl_diff_badge.setText(self.DIFF_LABELS.get(w.get("difficulty", ""), ""))
        self.lbl_meaning.setText(w.get("meaning", ""))
        self.lbl_example.setText(w.get("example") or "Örnek cümle bulunmuyor.")
        self.lbl_counter.setText(f"{self._index + 1} / {len(self._words)}")

        synonyms = w.get("synonyms", [])
        if isinstance(synonyms, str):
            synonyms = [s.strip() for s in synonyms.split(",") if s.strip()]
        self.chip_row.set_chips(synonyms)
        self._update_nav_buttons()

    def next_word(self):
        self._show_word(self._index + 1)

    def prev_word(self):
        self._show_word(self._index - 1)

    def _speak_current(self):
        if self._words and 0 <= self._index < len(self._words):
            self.main_window.tts_manager.speak(self._words[self._index].get("word", ""))

    def _update_nav_buttons(self):
        total = len(self._words)
        self.btn_prev.setEnabled(self._index > 0)
        self.btn_next.setEnabled(self._index < total - 1)
        self.btn_shuffle.setEnabled(total > 1)

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        self.lbl_heading.setStyleSheet(f"color: {t['accent']}; background: transparent;")
        self.card.setStyleSheet(
            f"QFrame {{ background-color: {t['bg_card']}; border: 1.5px solid {t['border']}; border-radius: 14px; }}"
        )
        self.lbl_word.setStyleSheet(f"color: {t['text_primary']}; background: transparent;")
        self.lbl_counter.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
        self.lbl_diff_badge.setStyleSheet(
            f"background-color: {t['bg_surface']}; color: {t['text_primary']}; "
            f"border: 1px solid {t['border']}; border-radius: 8px; padding: 4px 10px;"
        )
        self.lbl_type.setStyleSheet(
            f"background-color: {t['badge_bg']}; color: {t['badge_fg']}; "
            f"border-radius: 8px; padding: 4px 10px;"
        )
        self.lbl_origin.setStyleSheet(
            f"background-color: {t['bg_surface']}; color: {t['text_secondary']}; "
            f"border: 1px solid {t['border']}; border-radius: 8px; padding: 4px 10px;"
        )
        self.lbl_meaning_title.setStyleSheet(f"color: {t['secondary_accent']}; background: transparent;")
        self.lbl_meaning.setStyleSheet(f"color: {t['text_primary']}; background: transparent;")
        self.example_frame.setStyleSheet(
            f"QFrame {{ background-color: {t['bg_surface']}; border: 1px solid {t['border']}; border-radius: 10px; }}"
        )
        self.lbl_example_title.setStyleSheet(f"color: {t['text_secondary']}; background: transparent; border: none;")
        self.lbl_example.setStyleSheet(f"color: {t['text_primary']}; font-style: italic; background: transparent; border: none;")
        self.lbl_syn_title.setStyleSheet(f"color: {t['secondary_accent']}; background: transparent;")
        self.chip_row.refresh_theme(has_chips=bool(self._words and self._words[self._index].get("synonyms")))
