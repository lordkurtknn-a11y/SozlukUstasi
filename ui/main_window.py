"""
Ana pencere - SÖZLÜK USTASI
MainWindow(QMainWindow) – tüm sayfaları, tema geçişini, ses efektlerini,
animasyonlu sayfa geçişlerini ve başarı bildirimlerini yönetir.
"""

import os
import sys

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel,
    QMainWindow, QStackedWidget, QVBoxLayout, QWidget,
)

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_RESOURCE_DIR = getattr(sys, "_MEIPASS", _BASE_DIR)
_APP_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else _BASE_DIR
if _BASE_DIR not in sys.path:
    sys.path.insert(0, _BASE_DIR)

from core.achievements import AchievementSystem
from core.sound_manager import SoundManager
from core.tdk_manager import TDKManager
from core.tts_manager import TTSManager
from core.word_manager import WordManager
from database.database import DatabaseManager
from ui.achievements_page import AchievementsPage
from ui.home_page import HomePage
from ui.learning_page import LearningPage
from ui.quiz_page import QuizPage
from ui.quiz_setup_page import QuizSetupPage
from ui.result_page import ResultPage
from ui.settings_page import SettingsPage
from ui.statistics_page import StatisticsPage
from ui.theme import ThemeManager


class _AchievementToast(QFrame):
    """Başarı kazanıldığında gösterilen animasyonlu bildirim kartı."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setFixedWidth(360)
        self.hide()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)

        self.icon_lbl = QLabel("🏆")
        self.icon_lbl.setFont(QFont("Segoe UI Emoji", 24))

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self.title_lbl = QLabel("Yeni Başarı Kazanıldı!")
        self.title_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.desc_lbl = QLabel("")
        self.desc_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.desc_lbl.setWordWrap(True)

        text_col.addWidget(self.title_lbl)
        text_col.addWidget(self.desc_lbl)

        layout.addWidget(self.icon_lbl)
        layout.addLayout(text_col, stretch=1)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(4200)
        self._hide_timer.timeout.connect(self._fade_out)

    def show_achievements(self, achievements: list[dict]):
        if not achievements:
            return
        names = " • ".join(a["name"] for a in achievements)
        t = ThemeManager.get_theme()
        self.setStyleSheet(
            f"QFrame {{ background-color: {t['bg_card']}; border: 2px solid {t['warning']}; border-radius: 12px; }}"
        )
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")
        self.title_lbl.setStyleSheet(f"color: {t['warning']}; background: transparent; border: none;")
        self.desc_lbl.setStyleSheet(f"color: {t['text_primary']}; background: transparent; border: none;")
        self.desc_lbl.setText(names)

        self.adjustSize()
        self._reposition()
        self.show()
        self.raise_()

        effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(320)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
        self._anim = anim
        self._hide_timer.start()

    def _fade_out(self):
        effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(350)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.finished.connect(self.hide)
        anim.start()
        self._anim = anim

    def _reposition(self):
        pw = self.parent().width() if self.parent() else 900
        self.move(max(16, pw - self.width() - 24), 20)


class MainWindow(QMainWindow):
    """SÖZLÜK USTASI ana masaüstü penceresi."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("SÖZLÜK USTASI – Türkçe Kelime Bilgi Yarışması")
        self.setMinimumSize(940, 660)
        self.resize(1120, 760)

        icon_path = os.path.join(_RESOURCE_DIR, "assets", "icons", "app_icon.svg")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # --- Çekirdek yöneticiler ---
        db_path = os.path.join(_APP_DIR, "database", "sozluk.db")
        self.db = DatabaseManager(db_path)
        self.word_manager = WordManager(self.db)
        self.tdk_manager = TDKManager()
        self.achievement_system = AchievementSystem(self.db)

        json_path = os.path.join(_RESOURCE_DIR, "data", "words.json")
        if os.path.exists(json_path):
            self.word_manager.load_words_from_json(json_path, update_existing=True)

        bitisik_path = os.path.join(_RESOURCE_DIR, "data", "bitisik_ayri.json")
        if os.path.exists(bitisik_path):
            self.db.import_bitisik_from_json(bitisik_path)

        for extra_file in ("turkce_karsiliklar.json", "es_zit_anlam.json", "deyimler_atasozleri.json"):
            ep = os.path.join(_RESOURCE_DIR, "data", extra_file)
            if os.path.exists(ep):
                self.db.import_extra_questions_from_json(ep)

        settings = self.db.get_settings()
        self.sound_manager = SoundManager(
            os.path.join(_RESOURCE_DIR, "assets", "sounds"),
            enabled=bool(settings.get("sound_enabled", 1)),
        )
        self.tts_manager = TTSManager(enabled=True)
        ThemeManager.set_theme(settings.get("theme", "dark"))
        self.setStyleSheet(ThemeManager.get_stylesheet())

        # --- Sayfa yığını ---
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self._pages: dict[str, QWidget] = {}
        self._build_pages()
        self._toast = _AchievementToast(self)

        self.show_home()

    def _build_pages(self):
        page_classes = {
            "home_page": HomePage,
            "quiz_setup_page": QuizSetupPage,
            "quiz_page": QuizPage,
            "result_page": ResultPage,
            "learning_page": LearningPage,
            "stats_page": StatisticsPage,
            "achievements_page": AchievementsPage,
            "settings_page": SettingsPage,
        }
        for name, cls in page_classes.items():
            widget = cls(self)
            self._pages[name] = widget
            self.stack.addWidget(widget)

    # ------------------------------------------------------------------
    # Animasyonlu Sayfa Geçişi
    # ------------------------------------------------------------------

    def show_page(self, page_name: str):
        widget = self._pages.get(page_name)
        if widget is None:
            return

        # Quiz sayfasından çıkılıyorsa zamanlayıcıları güvenle durdur
        if page_name != "quiz_page":
            quiz_page = self._pages.get("quiz_page")
            if quiz_page and hasattr(quiz_page, "stop_timers"):
                quiz_page.stop_timers()

        self.stack.setCurrentWidget(widget)

        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(260)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.finished.connect(lambda: widget.setGraphicsEffect(None))
        anim.start()
        self._current_anim = anim

    # ------------------------------------------------------------------
    # Yönlendirme
    # ------------------------------------------------------------------

    def show_home(self):
        home: HomePage = self._pages["home_page"]  # type: ignore[assignment]
        total = self.db.get_word_count()
        counts = {
            "kolay": self.db.get_word_count("kolay"),
            "orta": self.db.get_word_count("orta"),
            "zor": self.db.get_word_count("zor"),
        }
        home.update_word_count(total, counts)
        self.show_page("home_page")

    def show_quiz_setup(self, mode: str):
        setup: QuizSetupPage = self._pages["quiz_setup_page"]  # type: ignore[assignment]
        setup.update_mode(mode)
        self.show_page("quiz_setup_page")

    def show_quiz(self, mode: str, difficulty: str, count: int):
        quiz: QuizPage = self._pages["quiz_page"]  # type: ignore[assignment]
        quiz.start_quiz(mode, difficulty, count)
        self.show_page("quiz_page")

    def on_quiz_completed(self, results: dict):
        """Yarışma bitince SQLite kaydı yapar, başarıları kontrol eder ve sonuç ekranını açar."""
        player_name = str(self.db.get_settings().get("player_name", "Oyuncu")).strip() or "Oyuncu"
        session_record = {
            "player_name": player_name,
            "mode": results.get("mode", "anlam"),
            "difficulty": results.get("difficulty", "karisik"),
            "total_questions": results.get("total", 0),
            "correct_answers": results.get("correct", 0),
            "wrong_answers": results.get("wrong", 0),
            "skipped": results.get("skipped", 0),
            "score": results.get("score", 0),
            "accuracy": results.get("accuracy", 0.0),
            "longest_streak": results.get("longest_streak", 0),
        }
        self.db.save_game_session(session_record)
        self.db.update_statistics(session_record)

        stats = self.db.get_statistics()
        newly_earned = self.achievement_system.check_session_achievements(results, stats)

        result_page: ResultPage = self._pages["result_page"]  # type: ignore[assignment]
        result_page.load_results(results)
        self.show_page("result_page")

        if newly_earned:
            self.sound_manager.play("achievement")
            self._toast.show_achievements(newly_earned)

    def show_learning(self):
        learning: LearningPage = self._pages["learning_page"]  # type: ignore[assignment]
        learning.refresh()
        self.show_page("learning_page")

    def show_statistics(self):
        stats: StatisticsPage = self._pages["stats_page"]  # type: ignore[assignment]
        stats.refresh()
        self.show_page("stats_page")

    def show_achievements(self):
        ach: AchievementsPage = self._pages["achievements_page"]  # type: ignore[assignment]
        ach.refresh()
        self.show_page("achievements_page")

    def show_settings(self):
        sett: SettingsPage = self._pages["settings_page"]  # type: ignore[assignment]
        sett.refresh()
        self.show_page("settings_page")

    # ------------------------------------------------------------------
    # Tema ve Pencere Olayları
    # ------------------------------------------------------------------

    def apply_theme(self, theme_name: str):
        ThemeManager.set_theme(theme_name)
        self.setStyleSheet(ThemeManager.get_stylesheet())
        self.db.save_settings({"theme": theme_name})
        for page in self._pages.values():
            if hasattr(page, "refresh_theme"):
                page.refresh_theme()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_toast") and self._toast.isVisible():
            self._toast._reposition()

    def closeEvent(self, event):
        try:
            quiz_page = self._pages.get("quiz_page")
            if quiz_page and hasattr(quiz_page, "stop_timers"):
                quiz_page.stop_timers()
            self.db.save_settings({"theme": ThemeManager.current_theme})
        except Exception:
            pass
        event.accept()
