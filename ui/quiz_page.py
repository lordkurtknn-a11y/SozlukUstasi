"""
Yarışma sayfası - SÖZLÜK USTASI
QuizPage(QWidget) – Kelimenin Anlamı ve Kelimenin Doğru Yazılışı oyun modları.
"""

import random

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QCursor, QFont, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QMessageBox,
    QProgressBar, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from core.quiz_engine import QuizEngine
from core.scoring import ScoringEngine
from ui.theme import ThemeManager


class _OptionButton(QPushButton):
    """Uzun Türkçe anlamları taşmadan sarabilen A/B/C/D şık butonu."""

    def __init__(self, prefix: str, parent=None):
        super().__init__(parent)
        self.prefix = prefix
        self.state = "normal"  # normal | correct | wrong | faded
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(68)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(12)

        self.badge_lbl = QLabel(prefix)
        self.badge_lbl.setFixedSize(30, 30)
        self.badge_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.badge_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.text_lbl = QLabel("")
        self.text_lbl.setWordWrap(True)
        self.text_lbl.setFont(QFont("Segoe UI", 11))
        self.text_lbl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.text_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout.addWidget(self.badge_lbl)
        layout.addWidget(self.text_lbl, stretch=1)
        self.apply_state("normal")

    def set_option_text(self, text: str):
        self.text_lbl.setText(text)

    def apply_state(self, state: str):
        self.state = state
        t = ThemeManager.get_theme()
        if state == "correct":
            bg, border, fg = t["success"], t["success"], "#ffffff"
            badge_bg, badge_fg = "rgba(255,255,255,0.22)", "#ffffff"
        elif state == "wrong":
            bg, border, fg = t["error"], t["error"], "#ffffff"
            badge_bg, badge_fg = "rgba(255,255,255,0.22)", "#ffffff"
        elif state == "faded":
            bg, border, fg = t["bg_surface"], t["border"], t["text_secondary"]
            badge_bg, badge_fg = t["bg_secondary"], t["text_secondary"]
        else:
            bg, border, fg = t["bg_card"], t["border"], t["text_primary"]
            badge_bg, badge_fg = t["badge_bg"], t["badge_fg"]

        self.setStyleSheet(
            f"QPushButton {{ background-color: {bg}; border: 1.5px solid {border}; "
            f"border-radius: 12px; text-align: left; }}"
            f"QPushButton:hover {{ border-color: {t['accent'] if state == 'normal' else border}; "
            f"background-color: {t['card_hover'] if state == 'normal' else bg}; }}"
        )
        self.badge_lbl.setStyleSheet(
            f"background-color: {badge_bg}; color: {badge_fg}; "
            f"border-radius: 15px; border: none;"
        )
        self.text_lbl.setStyleSheet(f"color: {fg}; background: transparent; border: none;")


class QuizPage(QWidget):
    """Kelimenin Anlamı ve Kelimenin Doğru Yazılışı yarışma ekranı."""

    MODE_TITLES = {
        "anlam": "🎯 Kelimenin Anlamı",
        "yazim": "✍️ Kelimenin Doğru Yazılışı",
        "bitisik": "🔀 Bitişik mi Ayrı mı?",
        "karsilik": "🇹🇷 Türkçe Karşılık",
        "es_zit": "🔄 Eş / Zıt Anlam",
        "deyim": "💬 Deyim & Atasözü",
        "yanlis_tekrar": "🔁 Yanlış Defterim",
        "karisik": "🎲 Karışık Mod",
        "maraton": "🔥 Maraton (Tek Hak)",
    }
    DIFF_TITLES = {
        "kolay": "Kolay",
        "orta": "Orta",
        "zor": "Zor",
    }

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._engine: QuizEngine | None = None
        self._question_time: int = 10
        self._time_left: int = 10
        self._answered: bool = False
        self._joker_50_used: bool = False
        self._joker_hint_used: bool = False

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._on_timer_tick)

        self._next_timer = QTimer(self)
        self._next_timer.setSingleShot(True)
        self._next_timer.setInterval(1200)
        self._next_timer.timeout.connect(self._advance_or_finish)

        self._build_ui()
        self._setup_shortcuts()
        self.refresh_theme()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 20, 32, 20)
        root.setSpacing(14)

        # ---- Üst Bilgi Çubuğu ----
        top_bar = QHBoxLayout()
        top_bar.setSpacing(12)

        self.lbl_mode = QLabel("🎯 Kelimenin Anlamı")
        self.lbl_mode.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))

        self.lbl_diff = QLabel("Kolay")
        self.lbl_diff.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))

        self.lbl_progress = QLabel("Soru 1/10")
        self.lbl_progress.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))

        self.lbl_score = QLabel("Puan: 0")
        self.lbl_score.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))

        self.lbl_streak = QLabel("🔥 Seri: 0")
        self.lbl_streak.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))

        self.btn_quit = QPushButton("✕ Çık")
        self.btn_quit.setFixedWidth(84)
        self.btn_quit.clicked.connect(self._on_quit)

        top_bar.addWidget(self.lbl_mode)
        top_bar.addWidget(self.lbl_diff)
        top_bar.addStretch()
        top_bar.addWidget(self.lbl_progress)
        top_bar.addSpacing(8)
        top_bar.addWidget(self.lbl_score)
        top_bar.addSpacing(8)
        top_bar.addWidget(self.lbl_streak)
        top_bar.addSpacing(12)
        top_bar.addWidget(self.btn_quit)
        root.addLayout(top_bar)

        # ---- Soru Kartı ----
        self.card = QFrame()
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(28, 22, 28, 22)
        card_layout.setSpacing(10)

        self.lbl_prompt_hint = QLabel("")
        self.lbl_prompt_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_prompt_hint.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        card_layout.addWidget(self.lbl_prompt_hint)

        self.lbl_word = QLabel("—")
        self.lbl_word.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_word.setWordWrap(True)
        card_layout.addWidget(self.lbl_word)

        self.lbl_word_meta = QLabel("")
        self.lbl_word_meta.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_word_meta.setFont(QFont("Segoe UI", 10))
        card_layout.addWidget(self.lbl_word_meta)

        root.addWidget(self.card, stretch=2)

        # ---- Geri Sayım Sayacı ----
        timer_row = QHBoxLayout()
        timer_row.setSpacing(12)

        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(14)

        self.lbl_timer = QLabel("10 sn")
        self.lbl_timer.setFixedWidth(56)
        self.lbl_timer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_timer.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))

        timer_row.addWidget(self.progress_bar, stretch=1)
        timer_row.addWidget(self.lbl_timer)
        root.addLayout(timer_row)

        # ---- A/B/C/D Seçenek Izgarası ----
        self.choice_buttons: list[_OptionButton] = []
        grid = QGridLayout()
        grid.setSpacing(12)
        for i, prefix in enumerate(["A", "B", "C", "D"]):
            btn = _OptionButton(prefix, self)
            btn.clicked.connect(lambda checked, idx=i: self._on_option_clicked(idx))
            self.choice_buttons.append(btn)
            r, c = divmod(i, 2)
            grid.addWidget(btn, r, c)
        root.addLayout(grid, stretch=3)

        # ---- Alt Durum / Joker / Ses / Boş Bırak Satırı ----
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(8)
        self.lbl_feedback = QLabel("")
        self.lbl_feedback.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.lbl_feedback.setWordWrap(True)

        self.btn_speak = QPushButton("🔊 Dinle (T)")
        self.btn_speak.setFixedWidth(105)
        self.btn_speak.clicked.connect(self._on_speak_clicked)

        self.btn_joker_50 = QPushButton("💡 %50 Ele")
        self.btn_joker_50.setFixedWidth(105)
        self.btn_joker_50.clicked.connect(self._on_joker_50)

        self.btn_joker_hint = QPushButton("🔍 İpucu")
        self.btn_joker_hint.setFixedWidth(95)
        self.btn_joker_hint.clicked.connect(self._on_joker_hint)

        self.btn_skip = QPushButton("⏭ Boş (Space)")
        self.btn_skip.setFixedWidth(120)
        self.btn_skip.clicked.connect(self._on_skip_clicked)

        bottom_row.addWidget(self.lbl_feedback, stretch=1)
        bottom_row.addWidget(self.btn_speak)
        bottom_row.addWidget(self.btn_joker_50)
        bottom_row.addWidget(self.btn_joker_hint)
        bottom_row.addWidget(self.btn_skip)
        root.addLayout(bottom_row)

    def _setup_shortcuts(self):
        for idx, keys in enumerate([("A", "1"), ("B", "2"), ("C", "3"), ("D", "4")]):
            for k in keys:
                sc = QShortcut(QKeySequence(k), self)
                sc.activated.connect(lambda i=idx: self._on_shortcut_option(i))
        sc_skip = QShortcut(QKeySequence(Qt.Key.Key_Space), self)
        sc_skip.activated.connect(self._on_skip_clicked)
        sc_speak = QShortcut(QKeySequence("T"), self)
        sc_speak.activated.connect(self._on_speak_clicked)

    def _on_shortcut_option(self, idx: int):
        if (
            self.isVisible()
            and idx < len(self.choice_buttons)
            and not self.choice_buttons[idx].isHidden()
            and self.choice_buttons[idx].isEnabled()
        ):
            self._on_option_clicked(idx)

    # ------------------------------------------------------------------
    # Yaşam Döngüsü
    # ------------------------------------------------------------------

    def start_quiz(self, mode: str, difficulty: str | None, count: int):
        self.stop_timers()
        settings = self.main_window.db.get_settings()
        self._question_time = max(5, int(settings.get("question_time", 10)))

        self._engine = QuizEngine(
            self.main_window.db,
            self.main_window.word_manager,
            ScoringEngine(),
            mode=mode,
            difficulty=difficulty,
            question_count=count,
        )
        try:
            self._engine.start()
        except ValueError as exc:
            QMessageBox.warning(self, "Yetersiz Kelime", str(exc))
            self.main_window.show_home()
            return

        self.lbl_mode.setText(self.MODE_TITLES.get(self._engine.mode, self._engine.mode))
        self._joker_50_used = False
        self._joker_hint_used = False
        if difficulty and difficulty in self.DIFF_TITLES:
            self.lbl_diff.setText(self.DIFF_TITLES[difficulty])
            self.lbl_diff.setVisible(True)
        else:
            self.lbl_diff.setVisible(False)
        self._show_current_question()

    def stop_timers(self):
        self._timer.stop()
        self._next_timer.stop()

    def _show_current_question(self):
        if not self._engine:
            return
        q = self._engine.get_current_question()
        if q is None:
            self._finish_quiz()
            return

        self._answered = False
        self.btn_skip.setEnabled(self._engine.mode != "maraton")
        self.btn_joker_50.setEnabled((not self._joker_50_used) and len(q.get("options", [])) == 4)
        self.btn_joker_hint.setEnabled(not self._joker_hint_used)
        self.lbl_feedback.setText("")

        qm = q["question_mode"]
        if qm == "bitisik":
            self.lbl_prompt_hint.setText("Hangisinin yazılışı TDK Yazım Kılavuzu'na göre doğrudur?")
            self.lbl_word.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
            self.lbl_word.setText(q["prompt"])
        elif qm == "yazim":
            self.lbl_prompt_hint.setText("Aşağıdakilerden hangisinin yazılışı doğrudur?")
            self.lbl_word.setFont(QFont("Segoe UI", 17, QFont.Weight.Bold))
            self.lbl_word.setText(q["prompt"])
        elif qm == "karsilik":
            self.lbl_prompt_hint.setText("Bu yabancı kökenli kelimenin TDK Türkçe karşılığı hangisidir?")
            self.lbl_word.setFont(QFont("Segoe UI", 26, QFont.Weight.Bold))
            self.lbl_word.setText(q["prompt"])
        elif qm == "es_zit":
            self.lbl_prompt_hint.setText("İstenen eş veya zıt anlamlı kelime hangisidir?")
            self.lbl_word.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
            self.lbl_word.setText(q["prompt"])
        elif qm == "deyim":
            self.lbl_prompt_hint.setText("Bu deyim / atasözünün doğru anlamı hangisidir?")
            self.lbl_word.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
            self.lbl_word.setText(q["prompt"])
        else:
            self.lbl_prompt_hint.setText("Bu kelimenin TDK sözlüğündeki doğru anlamı hangisidir?")
            prompt_len = len(q["prompt"])
            font_pt = 19 if prompt_len > 26 else (24 if prompt_len > 16 else 30)
            self.lbl_word.setFont(QFont("Segoe UI", font_pt, QFont.Weight.Bold))
            self.lbl_word.setText(q["prompt"])

        meta_parts = []
        if q.get("word_type"):
            meta_parts.append(q["word_type"])
        if q.get("origin"):
            meta_parts.append(f"Köken: {q['origin']}")
        self.lbl_word_meta.setText("  •  ".join(meta_parts))

        options = q.get("options", [])
        for i, btn in enumerate(self.choice_buttons):
            if i < len(options):
                btn.setVisible(True)
                btn.set_option_text(options[i])
                btn.setEnabled(True)
                btn.apply_state("normal")
            else:
                btn.setVisible(False)
                btn.setEnabled(False)

        self._update_top_bar()
        self._reset_timer()
        self._timer.start()

    # ------------------------------------------------------------------
    # Etkileşim
    # ------------------------------------------------------------------

    def _on_option_clicked(self, index: int):
        if self._answered or not self._engine:
            return
        self._answered = True
        self._timer.stop()
        self.btn_skip.setEnabled(False)

        res = self._engine.submit_answer(index, time_remaining=self._time_left)
        if res.get("already_answered"):
            return

        correct_idx = res["correct_index"]
        is_correct = res["is_correct"]
        bonus_msg = res.get("bonus_message")

        for i, btn in enumerate(self.choice_buttons):
            btn.setEnabled(False)
            if i == correct_idx:
                btn.apply_state("correct")
            elif i == index and not is_correct:
                btn.apply_state("wrong")
            else:
                btn.apply_state("faded")

        t = ThemeManager.get_theme()
        if is_correct:
            if bonus_msg:
                self.lbl_feedback.setText(f"🔥 Doğru! {bonus_msg}")
                self.lbl_feedback.setStyleSheet(f"color: {t['warning']}; background: transparent;")
                self.main_window.sound_manager.play("bonus")
            else:
                self.lbl_feedback.setText("✅ Doğru cevap! (+1 puan)")
                self.lbl_feedback.setStyleSheet(f"color: {t['success']}; background: transparent;")
                self.main_window.sound_manager.play("correct")
        else:
            self.lbl_feedback.setText("❌ Yanlış cevap! Seri sıfırlandı.")
            self.lbl_feedback.setStyleSheet(f"color: {t['error']}; background: transparent;")
            self.main_window.sound_manager.play("wrong")

        self._update_top_bar()
        self._next_timer.start()

    def _on_speak_clicked(self):
        if not self._engine or not self.isVisible():
            return
        q = self._engine.get_current_question()
        if q:
            self.main_window.tts_manager.speak(q.get("speak_text") or q.get("word", ""))

    def _on_joker_50(self):
        if self._answered or self._joker_50_used or not self._engine:
            return
        q = self._engine.get_current_question()
        if not q or len(q.get("options", [])) < 4:
            return
        self._joker_50_used = True
        self.btn_joker_50.setEnabled(False)
        wrong_indices = [i for i in range(4) if i != q["correct_index"] and self.choice_buttons[i].isEnabled()]
        for idx in random.sample(wrong_indices, min(2, len(wrong_indices))):
            self.choice_buttons[idx].setEnabled(False)
            self.choice_buttons[idx].apply_state("faded")
        t = ThemeManager.get_theme()
        self.lbl_feedback.setText("💡 %50 Eleme jokeri kullanıldı: 2 yanlış şık elendi!")
        self.lbl_feedback.setStyleSheet(f"color: {t['secondary_accent']}; background: transparent;")

    def _on_joker_hint(self):
        if self._answered or self._joker_hint_used or not self._engine:
            return
        q = self._engine.get_current_question()
        if not q:
            return
        self._joker_hint_used = True
        self.btn_joker_hint.setEnabled(False)
        correct_txt = q.get("correct_text", "")
        origin = q.get("origin") or "Belirtilmemiş"
        wtype = q.get("word_type") or "Sözcük"
        hint = f"🔍 İpucu: Tür={wtype}, Köken={origin}, İlk harf='{correct_txt[:1]}...'"
        t = ThemeManager.get_theme()
        self.lbl_feedback.setText(hint)
        self.lbl_feedback.setStyleSheet(f"color: {t['secondary_accent']}; background: transparent;")

    def _on_skip_clicked(self):
        if self._answered or not self._engine:
            return
        self._answered = True
        self._timer.stop()
        self.btn_skip.setEnabled(False)

        res = self._engine.skip()
        correct_idx = res["correct_index"]
        for i, btn in enumerate(self.choice_buttons):
            btn.setEnabled(False)
            btn.apply_state("correct" if i == correct_idx else "faded")

        t = ThemeManager.get_theme()
        self.lbl_feedback.setText("⏭ Soru boş bırakıldı.")
        self.lbl_feedback.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
        self._update_top_bar()
        self._next_timer.start()

    def _on_timer_tick(self):
        self._time_left -= 1
        self.lbl_timer.setText(f"{max(0, self._time_left)} sn")
        self.progress_bar.setValue(max(0, self._time_left))
        self._update_timer_color()

        if self._time_left <= 0:
            self._timer.stop()
            self._handle_timeout()

    def _handle_timeout(self):
        if self._answered or not self._engine:
            return
        self._answered = True
        self.btn_skip.setEnabled(False)

        res = self._engine.submit_timeout()
        correct_idx = res["correct_index"]

        for i, btn in enumerate(self.choice_buttons):
            btn.setEnabled(False)
            btn.apply_state("correct" if i == correct_idx else "faded")

        t = ThemeManager.get_theme()
        self.lbl_feedback.setText("⏰ Süre doldu! Soru otomatik olarak yanlış sayıldı.")
        self.lbl_feedback.setStyleSheet(f"color: {t['error']}; background: transparent;")
        self.main_window.sound_manager.play("timeout")
        self._update_top_bar()
        self._next_timer.start()

    def _advance_or_finish(self):
        if not self._engine:
            return
        if self._engine.next_question():
            self._show_current_question()
        else:
            self._finish_quiz()

    def _finish_quiz(self):
        self.stop_timers()
        if not self._engine:
            return
        results = self._engine.get_results()
        self.main_window.on_quiz_completed(results)

    def _on_quit(self):
        self.stop_timers()
        self.main_window.show_home()

    # ------------------------------------------------------------------
    # Görünüm yardımcıları
    # ------------------------------------------------------------------

    def _reset_timer(self):
        self._time_left = self._question_time
        self.progress_bar.setMaximum(self._question_time)
        self.progress_bar.setValue(self._question_time)
        self.lbl_timer.setText(f"{self._question_time} sn")
        self._update_timer_color()

    def _update_timer_color(self):
        t = ThemeManager.get_theme()
        ratio = self._time_left / max(1, self._question_time)
        if ratio > 0.5:
            color = t["success"]
        elif ratio > 0.25:
            color = t["warning"]
        else:
            color = t["error"]

        self.progress_bar.setStyleSheet(
            f"QProgressBar {{ background-color: {t['bg_surface']}; border: 1px solid {t['border']}; border-radius: 7px; }}"
            f"QProgressBar::chunk {{ background-color: {color}; border-radius: 6px; }}"
        )
        self.lbl_timer.setStyleSheet(f"color: {color}; background: transparent;")

    def _update_top_bar(self):
        if not self._engine:
            return
        summary = self._engine.se.get_summary()
        if self._engine.mode == "maraton":
            self.lbl_progress.setText(f"Maraton Soru #{self._engine.current_number()}")
        else:
            self.lbl_progress.setText(
                f"Soru {self._engine.current_number()}/{self._engine.total_questions()}"
            )
        self.lbl_score.setText(f"Puan: {summary['score']}")
        self.lbl_streak.setText(f"🔥 Seri: {summary['current_streak']}")

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        self.lbl_mode.setStyleSheet(
            f"color: {t['badge_fg']}; background-color: {t['badge_bg']}; "
            f"border-radius: 6px; padding: 4px 10px;"
        )
        self.lbl_diff.setStyleSheet(
            f"color: {t['text_secondary']}; background-color: {t['bg_surface']}; "
            f"border: 1px solid {t['border']}; border-radius: 6px; padding: 4px 10px;"
        )
        self.lbl_score.setStyleSheet(f"color: {t['warning']}; background: transparent;")
        self.lbl_streak.setStyleSheet(f"color: {t['accent']}; background: transparent;")
        self.card.setStyleSheet(
            f"QFrame {{ background-color: {t['bg_card']}; border: 1.5px solid {t['border']}; border-radius: 14px; }}"
        )
        self.lbl_prompt_hint.setStyleSheet(f"color: {t['secondary_accent']}; background: transparent;")
        self.lbl_word.setStyleSheet(f"color: {t['text_primary']}; background: transparent;")
        self.lbl_word_meta.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
        for btn in self.choice_buttons:
            btn.apply_state(btn.state)
        self._update_timer_color()
