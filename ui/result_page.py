"""
Sonuç sayfası - SÖZLÜK USTASI
ResultPage(QWidget) – yarışma özeti, doğru/yanlış kelimeler ve doğru cevapları.
"""

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, QRect, Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QTabWidget, QVBoxLayout, QWidget,
)

from ui.theme import ThemeManager


class _SummaryCard(QFrame):
    """Özet istatistik kartı."""

    def __init__(self, title: str, value: str, color: str, parent=None):
        super().__init__(parent)
        self.color = color
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(4)
        layout.setContentsMargins(10, 10, 10, 10)

        self.lbl_val = QLabel(str(value))
        self.lbl_val.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        self.lbl_val.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_title = QLabel(title)
        self.lbl_title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_title.setWordWrap(True)

        layout.addWidget(self.lbl_val)
        layout.addWidget(self.lbl_title)
        self.refresh_theme()

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        self.setStyleSheet(
            f"QFrame {{ background-color: {t['bg_card']}; border: 1.5px solid {self.color}; border-radius: 12px; }}"
        )
        self.lbl_val.setStyleSheet(f"color: {self.color}; background: transparent; border: none;")
        self.lbl_title.setStyleSheet(f"color: {t['text_secondary']}; background: transparent; border: none;")


class _BadgeWidget(QLabel):
    """Animasyonlu performans rozeti."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFont(QFont("Segoe UI Emoji", 28))
        self.setFixedSize(76, 76)
        self.hide()

    def show_animated(self):
        t = ThemeManager.get_theme()
        self.setStyleSheet(
            f"QLabel {{ color: {t['warning']}; background-color: {t['bg_card']}; "
            f"border: 2.5px solid {t['warning']}; border-radius: 38px; }}"
        )
        self.show()
        anim = QPropertyAnimation(self, b"geometry", self)
        anim.setDuration(550)
        g = self.geometry()
        anim.setStartValue(QRect(g.x(), g.y() - 18, g.width(), g.height()))
        anim.setEndValue(g)
        anim.setEasingCurve(QEasingCurve.Type.OutBounce)
        anim.start()
        self._anim = anim


class ResultPage(QWidget):
    """Yarışma sonuç ekranı."""

    MODE_NAMES = {
        "anlam": "Kelimenin Anlamı",
        "yazim": "Kelimenin Doğru Yazılışı",
        "bitisik": "Bitişik mi Ayrı mı?",
        "karsilik": "Türkçe Karşılık",
        "es_zit": "Eş / Zıt Anlam",
        "deyim": "Deyim & Atasözü",
        "yanlis_tekrar": "Yanlış Defterim",
        "karisik": "Karışık Mod",
        "maraton": "Maraton (Tek Hak)",
    }
    DIFF_NAMES = {
        "kolay": "Kolay",
        "orta": "Orta",
        "zor": "Zor",
        "karisik": "Karışık",
    }

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._results: dict = {}
        self._summary_cards: list[_SummaryCard] = []
        self._build_ui()
        self.refresh_theme()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 22, 32, 22)
        root.setSpacing(14)

        # ---- Başlık ve Rozet ----
        header_row = QHBoxLayout()
        header_col = QVBoxLayout()
        header_col.setSpacing(4)

        self.lbl_title = QLabel("🏆 Yarışma Tamamlandı!")
        self.lbl_title.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))

        self.lbl_meta = QLabel("")
        self.lbl_meta.setFont(QFont("Segoe UI", 11))

        header_col.addWidget(self.lbl_title)
        header_col.addWidget(self.lbl_meta)

        self.badge = _BadgeWidget("🏆")
        header_row.addLayout(header_col, stretch=1)
        header_row.addWidget(self.badge)
        root.addLayout(header_row)

        # ---- Özet Kartlar Satırı ----
        self.cards_row = QHBoxLayout()
        self.cards_row.setSpacing(10)
        root.addLayout(self.cards_row)

        # ---- Doğru / Yanlış Kelimeler Sekmeleri ----
        self.tabs = QTabWidget()

        self.scroll_correct = QScrollArea()
        self.scroll_correct.setWidgetResizable(True)
        self.correct_container = QWidget()
        self.correct_layout = QVBoxLayout(self.correct_container)
        self.correct_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.correct_layout.setSpacing(6)
        self.scroll_correct.setWidget(self.correct_container)
        self.tabs.addTab(self.scroll_correct, "✅ Doğru Cevaplananlar")

        self.scroll_wrong = QScrollArea()
        self.scroll_wrong.setWidgetResizable(True)
        self.wrong_container = QWidget()
        self.wrong_layout = QVBoxLayout(self.wrong_container)
        self.wrong_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.wrong_layout.setSpacing(6)
        self.scroll_wrong.setWidget(self.wrong_container)
        self.tabs.addTab(self.scroll_wrong, "❌ Yanlış ve Boş Bırakılanlar")

        root.addWidget(self.tabs, stretch=1)

        # ---- Alt Butonlar ----
        btn_row = QHBoxLayout()
        btn_row.setSpacing(14)

        self.btn_replay = QPushButton("🔄 Tekrar Oyna")
        self.btn_replay.setMinimumHeight(46)
        self.btn_replay.clicked.connect(self._on_replay)

        self.btn_home = QPushButton("🏠 Ana Menüye Dön")
        self.btn_home.setMinimumHeight(46)
        self.btn_home.clicked.connect(self.main_window.show_home)

        btn_row.addWidget(self.btn_replay)
        btn_row.addWidget(self.btn_home)
        root.addLayout(btn_row)

    def load_results(self, results: dict):
        self._results = results
        self._render_results()

    def _render_results(self):
        t = ThemeManager.get_theme()
        results = self._results
        if not results:
            return

        total = results.get("total", 0)
        correct = results.get("correct", 0)
        wrong = results.get("wrong", 0)
        skipped = results.get("skipped", 0)
        score = results.get("score", 0)
        streak = results.get("longest_streak", 0)
        pct = results.get("accuracy", round(correct / total * 100, 1) if total else 0.0)
        mode = self.MODE_NAMES.get(results.get("mode", ""), results.get("mode", ""))
        diff = self.DIFF_NAMES.get(results.get("difficulty", ""), results.get("difficulty", ""))

        if pct == 100 and total > 0:
            title_text, badge_icon, title_color = "🏆 MÜKEMMEL! Kusursuz Performans!", "🏆", t["warning"]
        elif pct >= 80:
            title_text, badge_icon, title_color = "⭐ Harika! Çok Başarılı Bir Sonuç!", "⭐", t["success"]
        elif pct >= 50:
            title_text, badge_icon, title_color = "👍 İyi Çalışma! Gelişmeye Devam!", "👍", t["secondary_accent"]
        else:
            title_text, badge_icon, title_color = "📚 Öğrenme Moduyla Tekrar Et!", "📚", t["accent"]

        self.lbl_title.setText(title_text)
        self.lbl_title.setStyleSheet(f"color: {title_color}; background: transparent;")
        if diff and diff != "Karışık":
            self.lbl_meta.setText(f"Mod: {mode}   •   Zorluk: {diff}")
        else:
            self.lbl_meta.setText(f"Mod: {mode}")
        self.badge.setText(badge_icon)
        self.badge.show_animated()

        # Özet kartları yeniden kur
        while self.cards_row.count():
            item = self.cards_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._summary_cards.clear()

        cards_spec = [
            ("Toplam Soru", str(total), t["secondary_accent"]),
            ("Doğru", str(correct), t["success"]),
            ("Yanlış", str(wrong), t["error"]),
            ("Boş", str(skipped), t["text_secondary"]),
            ("Toplam Puan", str(score), t["warning"]),
            ("Başarı Yüzdesi", f"%{pct:.1f}", t["accent"]),
            ("En Uzun Seri", str(streak), t["warning"]),
        ]
        for title, val, color in cards_spec:
            card = _SummaryCard(title, val, color)
            self._summary_cards.append(card)
            self.cards_row.addWidget(card)

        # Kelime listelerini doldur
        self._clear_layout(self.correct_layout)
        self._clear_layout(self.wrong_layout)

        correct_count = 0
        wrong_count = 0
        for q in results.get("questions", []):
            outcome = q.get("outcome", "wrong")
            word = q.get("word", "?")
            correct_text = q.get("correct_text", "")
            given_text = q.get("given_text", "—")

            if outcome == "correct":
                correct_count += 1
                self.correct_layout.addWidget(
                    self._make_row(f"✅  {word}", f"Doğru Cevap: {correct_text}", t["success_bg"], t["success"])
                )
            else:
                wrong_count += 1
                label_prefix = "⏭" if outcome == "skipped" else "❌"
                sub = f"Cevabınız: {given_text}   |   Doğru Cevap: {correct_text}"
                self.wrong_layout.addWidget(
                    self._make_row(f"{label_prefix}  {word}", sub, t["error_bg"], t["error"])
                )

        if correct_count == 0:
            self.correct_layout.addWidget(self._empty_label("Bu yarışmada doğru cevaplanan kelime yok."))
        if wrong_count == 0:
            self.wrong_layout.addWidget(self._empty_label("Tebrikler! Hiç yanlış veya boş bıraktığınız soru yok."))

        self.tabs.setTabText(0, f"✅ Doğru Cevaplananlar ({correct_count})")
        self.tabs.setTabText(1, f"❌ Yanlış / Boş ({wrong_count})")

    def _make_row(self, title: str, subtitle: str, bg: str, border: str) -> QFrame:
        t = ThemeManager.get_theme()
        frame = QFrame()
        frame.setStyleSheet(
            f"QFrame {{ background-color: {bg}; border: 1px solid {border}; border-radius: 10px; }}"
        )
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(3)

        lbl_t = QLabel(title)
        lbl_t.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        lbl_t.setStyleSheet(f"color: {t['text_primary']}; background: transparent; border: none;")
        layout.addWidget(lbl_t)

        lbl_s = QLabel(subtitle)
        lbl_s.setFont(QFont("Segoe UI", 10))
        lbl_s.setWordWrap(True)
        lbl_s.setStyleSheet(f"color: {t['text_secondary']}; background: transparent; border: none;")
        layout.addWidget(lbl_s)
        return frame

    def _empty_label(self, text: str) -> QLabel:
        t = ThemeManager.get_theme()
        lbl = QLabel(text)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet(f"color: {t['text_secondary']}; padding: 24px;")
        return lbl

    def _on_replay(self):
        if self._results:
            diff = self._results.get("difficulty")
            if diff == "karisik":
                diff = None
            self.main_window.show_quiz(
                self._results.get("mode", "anlam"),
                diff,
                self._results.get("total", 10),
            )

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        self.lbl_meta.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
        self.btn_replay.setStyleSheet(
            f"QPushButton {{ background-color: {t['success']}; color: #ffffff; border: none; "
            f"border-radius: 10px; font-size: 14px; font-weight: bold; }}"
        )
        self._render_results()

    @staticmethod
    def _clear_layout(layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
