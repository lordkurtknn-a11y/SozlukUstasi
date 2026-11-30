"""
Yarışma kurulum sayfası - SÖZLÜK USTASI
QuizSetupPage(QWidget) – soru sayısı seçimi.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from ui.theme import ThemeManager


class QuizSetupPage(QWidget):
    """Soru sayısı seçim sayfası."""

    MODE_LABELS = {
        "anlam": "🎯 Kelimenin Anlamı",
        "yazim": "✍️ Kelimenin Doğru Yazılışı",
        "bitisik": "🔀 Bitişik mi Ayrı mı?",
        "karsilik": "🇹🇷 Türkçe Karşılık",
        "es_zit": "🔄 Eş / Zıt Anlamlılar",
        "deyim": "💬 Deyimler ve Atasözleri",
        "yanlis_tekrar": "🔁 Yanlış Defterim",
        "karisik": "🎲 Karışık Mod",
    }
    MODE_DESCRIPTIONS = {
        "anlam": "Ekranda gösterilen Türkçe kelimenin TDK sözlüğündeki doğru anlamını seçin.",
        "yazim": "Verilen anlama karşılık gelen kelimenin doğru yazılışını 4 şık arasından bulun.",
        "bitisik": "Birçok mu bir çok mu? TDK Yazım Kılavuzu'na göre doğru bitişik/ayrı yazımı seçin.",
        "karsilik": "Yabancı kökenli kelimelerin TDK tarafından önerilen Türkçe karşılığını seçin.",
        "es_zit": "Verilen kelimenin istenen eş veya zıt anlamlısını bulun.",
        "deyim": "Türkçe deyim ve atasözlerinin doğru anlamını seçin.",
        "yanlis_tekrar": "Önceki yarışmalarda yanlış yaptığınız kelimeleri tekrar edip defterden temizleyin.",
        "karisik": "Tüm oyun modlarından karışık sorularla bilginizi sınayın.",
    }

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._mode = "anlam"
        self._selected_count: int | None = None
        self._count_buttons: dict[int, QPushButton] = {}
        self._frames: list[QFrame] = []
        self._build_ui()
        self.refresh_theme()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(60, 36, 60, 36)
        root.setSpacing(0)

        # ---- Üst geri satırı ----
        back_row = QHBoxLayout()
        self.back_btn = QPushButton("← Ana Menü")
        self.back_btn.setFixedWidth(120)
        self.back_btn.clicked.connect(self.main_window.show_home)
        back_row.addWidget(self.back_btn)
        back_row.addStretch()
        root.addLayout(back_row)
        root.addSpacing(24)

        # ---- Başlık ----
        self.title_label = QLabel("")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        root.addWidget(self.title_label)
        root.addSpacing(8)

        self.desc_label = QLabel("")
        self.desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.desc_label.setWordWrap(True)
        self.desc_label.setFont(QFont("Segoe UI", 12))
        root.addWidget(self.desc_label)
        root.addSpacing(36)

        # ---- Soru Sayısı Seçimi ----
        count_section = QFrame()
        self._frames.append(count_section)
        count_layout = QVBoxLayout(count_section)
        count_layout.setContentsMargins(28, 24, 28, 24)
        count_layout.setSpacing(16)

        self.count_heading = QLabel("Soru Sayısını Seçin")
        self.count_heading.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        count_layout.addWidget(self.count_heading)

        count_row = QHBoxLayout()
        count_row.setSpacing(14)
        for n in [10, 15, 20, 30]:
            btn = QPushButton(f"{n} Soru")
            btn.setFixedHeight(60)
            btn.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.clicked.connect(lambda checked, num=n: self._select_count(num))
            self._count_buttons[n] = btn
            count_row.addWidget(btn)
        count_layout.addLayout(count_row)

        self.avail_label = QLabel("")
        self.avail_label.setFont(QFont("Segoe UI", 10))
        count_layout.addWidget(self.avail_label)

        root.addWidget(count_section)
        root.addStretch()

        # ---- Başlat butonu ----
        self.start_btn = QPushButton("▶  Yarışmayı Başlat")
        self.start_btn.setFixedHeight(54)
        self.start_btn.setEnabled(False)
        self.start_btn.clicked.connect(self._start_quiz)
        root.addWidget(self.start_btn)

    def _select_count(self, num: int):
        self._selected_count = num
        self._style_selection_buttons()
        self._update_start_btn()

    def _update_start_btn(self):
        self.start_btn.setEnabled(self._selected_count is not None)

    def _start_quiz(self):
        if self._selected_count:
            self.main_window.show_quiz(
                self._mode,
                None,
                self._selected_count,
            )

    def update_mode(self, mode: str):
        self._mode = mode if mode in self.MODE_LABELS else "anlam"
        if self._mode == "bitisik":
            avail = self.main_window.db.get_bitisik_count()
        elif self._mode in ("karsilik", "es_zit", "deyim"):
            avail = self.main_window.db.get_extra_count(self._mode)
        elif self._mode == "yanlis_tekrar":
            avail = self.main_window.db.get_wrong_words_count()
        elif self._mode == "karisik":
            avail = (
                self.main_window.db.get_word_count()
                + self.main_window.db.get_bitisik_count()
                + self.main_window.db.get_extra_count("karsilik")
                + self.main_window.db.get_extra_count("es_zit")
                + self.main_window.db.get_extra_count("deyim")
            )
        else:
            avail = self.main_window.db.get_word_count()

        self._selected_count = None
        if self._mode == "yanlis_tekrar" and avail == 0:
            self.avail_label.setText(
                "Yanlış defteriniz şu an boş! Yarışmalarda yanlış yaptığınız kelimeler burada birikir."
            )
        else:
            self.avail_label.setText(f"Havuzda {avail} adet doğrulanmış TDK sorusu mevcut.")
        self.title_label.setText(self.MODE_LABELS.get(self._mode, self._mode))
        self.desc_label.setText(self.MODE_DESCRIPTIONS.get(self._mode, ""))
        self._style_selection_buttons()
        self._update_start_btn()

    def _style_selection_buttons(self):
        t = ThemeManager.get_theme()
        for n, btn in self._count_buttons.items():
            if n == self._selected_count:
                btn.setStyleSheet(
                    f"QPushButton {{ background-color: {t['accent']}; color: #ffffff; "
                    f"border: 2px solid {t['accent']}; border-radius: 10px; font-weight: bold; }}"
                )
            else:
                btn.setStyleSheet("")

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        self.title_label.setStyleSheet(f"color: {t['accent']}; background: transparent;")
        self.desc_label.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
        self.avail_label.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
        for frame in self._frames:
            frame.setStyleSheet(
                f"QFrame {{ background-color: {t['bg_card']}; border: 1px solid {t['border']}; border-radius: 12px; }}"
            )
        self.start_btn.setStyleSheet(
            f"QPushButton {{ background-color: {t['success']}; color: #ffffff; border: none; "
            f"border-radius: 10px; font-size: 15px; font-weight: bold; }}"
            f"QPushButton:disabled {{ background-color: {t['bg_surface']}; color: {t['text_secondary']}; border: 1px solid {t['border']}; }}"
        )
        self._style_selection_buttons()
