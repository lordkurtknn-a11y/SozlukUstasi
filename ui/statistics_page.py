"""
İstatistikler sayfası - SÖZLÜK USTASI
StatisticsPage(QWidget) – özet kartlar, QPainter grafikler, oyun moduna göre
başarı oranları, yarışma geçmişi ve istatistik sıfırlama.
"""

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QHeaderView, QLabel, QMessageBox, QProgressBar,
    QPushButton, QScrollArea, QSizePolicy, QTableWidget, QTableWidgetItem,
    QTabWidget, QVBoxLayout, QWidget,
)

from ui.theme import ThemeManager


class StatCard(QFrame):
    """Özet istatistik kartı."""

    def __init__(self, title: str, value: str, color: str, parent=None):
        super().__init__(parent)
        self.color = color
        self.setMinimumWidth(120)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        self.value_label = QLabel(value)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.value_label.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))

        self.title_label = QLabel(title)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setWordWrap(True)
        self.title_label.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))

        layout.addWidget(self.value_label)
        layout.addWidget(self.title_label)
        self.refresh_theme()

    def set_value(self, value: str):
        self.value_label.setText(value)

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        self.setStyleSheet(
            f"QFrame {{ background-color: {t['bg_card']}; border: 1.5px solid {self.color}; border-radius: 12px; }}"
        )
        self.value_label.setStyleSheet(f"color: {self.color}; background: transparent; border: none;")
        self.title_label.setStyleSheet(f"color: {t['text_secondary']}; background: transparent; border: none;")


class _BarChartWidget(QWidget):
    """Yatay/dikey çubuk grafik bileşeni (QPainter tabanlı)."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.title = title
        self._items: list[tuple[str, float, str, str]] = []  # (label, pct_0_100, val_text, color)
        self.setMinimumHeight(190)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_data(self, items: list[tuple[str, float, str, str]]):
        self._items = items
        self.update()

    def paintEvent(self, event):
        t = ThemeManager.get_theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        p.setPen(QPen(QColor(t["border"]), 1))
        p.setBrush(QColor(t["bg_card"]))
        p.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 12, 12)

        # Başlık
        p.setPen(QColor(t["text_primary"]))
        p.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        p.drawText(QRectF(16, 10, w - 32, 24), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.title)

        if not self._items:
            p.setPen(QColor(t["text_secondary"]))
            p.setFont(QFont("Segoe UI", 10))
            p.drawText(QRectF(16, 42, w - 32, h - 56), Qt.AlignmentFlag.AlignCenter, "Henüz yarışma verisi yok.")
            return

        top_y = 46
        avail_h = h - top_y - 16
        row_h = min(44, avail_h / max(1, len(self._items)))
        label_w = 165
        val_w = 90
        bar_x = 18 + label_w
        bar_max_w = max(40, w - bar_x - val_w - 20)

        for idx, (label, pct, val_text, color) in enumerate(self._items):
            cy = top_y + idx * row_h
            # Etiket
            p.setPen(QColor(t["text_primary"]))
            p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            p.drawText(QRectF(16, cy, label_w - 8, row_h - 6), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)

            # Arka plan çubuğu
            bar_rect = QRectF(bar_x, cy + (row_h - 18) / 2, bar_max_w, 16)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(t["bg_surface"]))
            p.drawRoundedRect(bar_rect, 8, 8)

            # Dolgu çubuğu
            clamped = max(0.0, min(100.0, pct))
            fill_w = bar_max_w * (clamped / 100.0)
            if fill_w > 0:
                fill_rect = QRectF(bar_x, cy + (row_h - 18) / 2, max(10.0, fill_w), 16)
                p.setBrush(QColor(color))
                p.drawRoundedRect(fill_rect, 8, 8)

            # Değer metni
            p.setPen(QColor(t["text_secondary"]))
            p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            p.drawText(QRectF(bar_x + bar_max_w + 8, cy, val_w, row_h - 6), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val_text)


class _TrendChartWidget(QWidget):
    """Son yarışmaların başarı yüzdesi sütun grafiği."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.title = title
        self._points: list[tuple[str, float]] = []  # (label, pct)
        self.setMinimumHeight(200)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_data(self, points: list[tuple[str, float]]):
        self._points = points
        self.update()

    def paintEvent(self, event):
        t = ThemeManager.get_theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        p.setPen(QPen(QColor(t["border"]), 1))
        p.setBrush(QColor(t["bg_card"]))
        p.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 12, 12)

        p.setPen(QColor(t["text_primary"]))
        p.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        p.drawText(QRectF(16, 10, w - 32, 24), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.title)

        if not self._points:
            p.setPen(QColor(t["text_secondary"]))
            p.setFont(QFont("Segoe UI", 10))
            p.drawText(QRectF(16, 42, w - 32, h - 56), Qt.AlignmentFlag.AlignCenter, "Son yarışmalar burada grafik olarak gösterilecek.")
            return

        left, right, top, bottom = 44, 18, 46, 30
        plot_w = max(60, w - left - right)
        plot_h = max(60, h - top - bottom)

        # Kılavuz çizgileri
        p.setFont(QFont("Segoe UI", 8))
        for pct_line in (0, 50, 100):
            y = top + plot_h * (1.0 - pct_line / 100.0)
            p.setPen(QPen(QColor(t["border"]), 1, Qt.PenStyle.DashLine))
            p.drawLine(int(left), int(y), int(w - right), int(y))
            p.setPen(QColor(t["text_secondary"]))
            p.drawText(QRectF(4, y - 8, 36, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"%{pct_line}")

        n = len(self._points)
        slot_w = plot_w / max(1, n)
        bar_w = min(38.0, slot_w * 0.56)

        for i, (lbl, pct) in enumerate(self._points):
            clamped = max(0.0, min(100.0, pct))
            bh = plot_h * (clamped / 100.0)
            bx = left + i * slot_w + (slot_w - bar_w) / 2
            by = top + plot_h - bh

            bar_color = t["success"] if clamped >= 75 else (t["warning"] if clamped >= 45 else t["error"])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(bar_color))
            if bh > 0:
                p.drawRoundedRect(QRectF(bx, by, bar_w, max(4.0, bh)), 5, 5)

            p.setPen(QColor(t["text_primary"]))
            p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            p.drawText(QRectF(bx - 6, max(top - 14, by - 16), bar_w + 12, 14), Qt.AlignmentFlag.AlignCenter, f"%{clamped:.0f}")

            p.setPen(QColor(t["text_secondary"]))
            p.setFont(QFont("Segoe UI", 8))
            p.drawText(QRectF(left + i * slot_w, top + plot_h + 4, slot_w, 20), Qt.AlignmentFlag.AlignCenter, lbl)


class StatisticsPage(QWidget):
    """İstatistikler ve grafikler sayfası."""

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._stat_cards: list[StatCard] = []
        self._progress_frames: list[QFrame] = []
        self._progress_bars: list[tuple[QProgressBar, QLabel, int, str]] = []
        self._build_ui()
        self.refresh_theme()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 20, 28, 20)
        root.setSpacing(14)

        # ---- Üst Başlık ----
        header = QHBoxLayout()
        self.back_btn = QPushButton("← Ana Menü")
        self.back_btn.setFixedWidth(120)
        self.back_btn.clicked.connect(self.main_window.show_home)

        self.title_lbl = QLabel("📊 İstatistikler")
        self.title_lbl.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        self.title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.refresh_btn = QPushButton("🔄 Yenile")
        self.refresh_btn.setFixedWidth(110)
        self.refresh_btn.clicked.connect(self.refresh)

        header.addWidget(self.back_btn)
        header.addStretch()
        header.addWidget(self.title_lbl)
        header.addStretch()
        header.addWidget(self.refresh_btn)
        root.addLayout(header)

        # ---- Özet Kartlar ----
        cards_row = QHBoxLayout()
        cards_row.setSpacing(10)
        t = ThemeManager.get_theme()
        card_defs = [
            ("Toplam Yarışma", t["secondary_accent"]),
            ("Toplam Soru", t["accent"]),
            ("Toplam Doğru", t["success"]),
            ("Toplam Yanlış", t["error"]),
            ("En Yüksek Puan", t["warning"]),
            ("En Yüksek Başarı", t["success"]),
            ("En Uzun Seri", t["warning"]),
        ]
        for title, color in card_defs:
            c = StatCard(title, "0", color)
            self._stat_cards.append(c)
            cards_row.addWidget(c)
        root.addLayout(cards_row)

        # ---- Sekmeler ----
        self.tabs = QTabWidget()
        self._build_charts_tab()
        self._build_history_tab()
        self._build_leaderboard_tab()
        self._build_progress_tab()
        root.addWidget(self.tabs, stretch=1)

        # ---- Alt Sıfırlama Butonu ----
        bottom = QHBoxLayout()
        bottom.addStretch()
        self.reset_btn = QPushButton("🗑️ İstatistikleri Sıfırla")
        self.reset_btn.setFixedHeight(40)
        self.reset_btn.clicked.connect(self._confirm_reset)
        bottom.addWidget(self.reset_btn)
        root.addLayout(bottom)

    def _build_charts_tab(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        self.mode_chart = _BarChartWidget("Oyun Modlarına Göre Başarı Oranları")
        self.trend_chart = _TrendChartWidget("Son Yarışmaların Başarı Yüzdesi Grafiği")
        layout.addWidget(self.mode_chart)
        layout.addWidget(self.trend_chart)
        layout.addStretch()

        scroll.setWidget(tab)
        self.tabs.addTab(scroll, "📈 Genel Bakış & Grafikler")

    def _build_history_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 12)

        self.history_table = QTableWidget()
        cols = ["Tarih", "Mod", "Zorluk", "Soru", "Doğru", "Yanlış", "Boş", "Puan", "Yüzde"]
        self.history_table.setColumnCount(len(cols))
        self.history_table.setHorizontalHeaderLabels(cols)
        self.history_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.history_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.history_table.verticalHeader().setVisible(False)
        layout.addWidget(self.history_table)
        self.tabs.addTab(tab, "📜 Yarışma Geçmişi")

    def _build_leaderboard_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 12)

        self.leaderboard_table = QTableWidget()
        cols = ["Sıra", "Oyuncu Adı", "En Yüksek Puan", "En Yüksek Başarı", "En Uzun Seri", "Toplam Oyun", "Toplam Doğru"]
        self.leaderboard_table.setColumnCount(len(cols))
        self.leaderboard_table.setHorizontalHeaderLabels(cols)
        self.leaderboard_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.leaderboard_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.leaderboard_table.setAlternatingRowColors(True)
        self.leaderboard_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.leaderboard_table.verticalHeader().setVisible(False)
        layout.addWidget(self.leaderboard_table)
        self.tabs.addTab(tab, "🏆 Liderlik Tablosu")

    def _build_progress_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        milestones = [
            (10, "🎓 Kelime Meraklısı (10 Doğru Cevap)", "#2fb36d"),
            (50, "🎯 Kelime Avcısı (50 Doğru Cevap)", "#4f8cff"),
            (100, "📚 Sözlük Ustası (100 Doğru Cevap)", "#e94560"),
            (500, "🌟 Türkçe Uzmanı (500 Doğru Cevap)", "#f59e0b"),
        ]
        for target, title, color in milestones:
            frame = QFrame()
            self._progress_frames.append(frame)
            fl = QVBoxLayout(frame)
            fl.setContentsMargins(14, 12, 14, 12)
            fl.setSpacing(6)

            top = QHBoxLayout()
            lbl_name = QLabel(title)
            lbl_name.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            lbl_pct = QLabel(f"0 / {target}")
            lbl_pct.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            top.addWidget(lbl_name)
            top.addStretch()
            top.addWidget(lbl_pct)

            bar = QProgressBar()
            bar.setMaximum(target)
            bar.setValue(0)
            bar.setTextVisible(False)
            bar.setFixedHeight(12)

            fl.addLayout(top)
            fl.addWidget(bar)
            layout.addWidget(frame)
            self._progress_bars.append((bar, lbl_pct, target, color))

        layout.addStretch()
        self.tabs.addTab(tab, "🎯 Hedef İlerlemesi")

    def refresh(self):
        db = self.main_window.db
        stats = db.get_statistics()
        mode_stats = db.get_mode_statistics()
        history = db.get_game_history(limit=50)

        total_games = stats.get("total_games", 0)
        total_q = stats.get("total_questions", 0)
        total_c = stats.get("total_correct", 0)
        total_w = stats.get("total_wrong", 0)
        high_score = stats.get("highest_score", 0)
        high_acc = stats.get("highest_accuracy", 0.0)
        longest_streak = stats.get("longest_streak", 0)

        vals = [
            str(total_games),
            str(total_q),
            str(total_c),
            str(total_w),
            str(high_score),
            f"%{high_acc:.1f}",
            str(longest_streak),
        ]
        for card, v in zip(self._stat_cards, vals):
            card.set_value(v)

        # Mod grafiği verisi
        t = ThemeManager.get_theme()
        chart_items = []
        mode_defs = [
            ("anlam", "Kelimenin Anlamı", t["secondary_accent"]),
            ("yazim", "Doğru Yazılış", t["accent"]),
            ("bitisik", "Bitişik mi Ayrı mı?", t["warning"]),
            ("karsilik", "Türkçe Karşılık", "#10b981"),
            ("es_zit", "Eş / Zıt Anlam", "#8b5cf6"),
            ("deyim", "Deyim & Atasözü", "#ec4899"),
            ("maraton", "Maraton (Tek Hak)", "#f97316"),
        ]
        for key, label, color in mode_defs:
            ms = mode_stats.get(key)
            if ms:
                acc = ms["accuracy"]
                games = ms["games"]
                chart_items.append((label, acc, f"%{acc:.1f} ({games} oyun)", color))
            elif total_games > 0:
                chart_items.append((label, 0.0, "%0.0 (0 oyun)", color))

        if total_q > 0:
            overall_acc = round(total_c / total_q * 100, 1)
            chart_items.append(("Genel Doğruluk", overall_acc, f"%{overall_acc:.1f} ({total_c}/{total_q})", t["success"]))
        self.mode_chart.set_data(chart_items)

        # Trend grafiği (son 10 oyun kronolojik)
        recent = list(reversed(history[:10]))
        trend_pts = [(f"#{i + 1}", float(s.get("accuracy", 0.0))) for i, s in enumerate(recent)]
        self.trend_chart.set_data(trend_pts)

        # Geçmiş tablosu
        mode_map = {
            "anlam": "Kelimenin Anlamı",
            "yazim": "Doğru Yazılış",
            "bitisik": "Bitişik mi Ayrı mı?",
            "karsilik": "Türkçe Karşılık",
            "es_zit": "Eş / Zıt Anlam",
            "deyim": "Deyim & Atasözü",
            "yanlis_tekrar": "Yanlış Defterim",
            "karisik": "Karışık",
            "maraton": "Maraton",
        }
        diff_map = {"kolay": "Kolay", "orta": "Orta", "zor": "Zor", "karisik": "Karışık"}
        self.history_table.setRowCount(0)
        for r_idx, s in enumerate(history):
            self.history_table.insertRow(r_idx)
            row_vals = [
                str(s.get("played_at", "")),
                mode_map.get(s.get("mode", ""), s.get("mode", "")),
                diff_map.get(s.get("difficulty", ""), s.get("difficulty", "")),
                str(s.get("total_questions", 0)),
                str(s.get("correct_answers", 0)),
                str(s.get("wrong_answers", 0)),
                str(s.get("skipped", 0)),
                str(s.get("score", 0)),
                f"%{s.get('accuracy', 0.0):.1f}",
            ]
            for c_idx, cell in enumerate(row_vals):
                item = QTableWidgetItem(cell)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.history_table.setItem(r_idx, c_idx, item)

        # İlerleme çubukları
        for bar, lbl, target, _ in self._progress_bars:
            bar.setValue(min(total_c, target))
            lbl.setText(f"{total_c} / {target}")

        # Liderlik tablosu
        leaders = db.get_leaderboard(limit=20)
        self.leaderboard_table.setRowCount(0)
        for idx, row in enumerate(leaders):
            self.leaderboard_table.insertRow(idx)
            rank_str = "🥇 1" if idx == 0 else ("🥈 2" if idx == 1 else ("🥉 3" if idx == 2 else str(idx + 1)))
            vals_l = [
                rank_str,
                str(row.get("player_name", "Oyuncu")),
                str(row.get("best_score", 0)),
                f"%{row.get('best_accuracy', 0.0):.1f}",
                str(row.get("best_streak", 0)),
                str(row.get("total_games", 0)),
                str(row.get("total_correct", 0)),
            ]
            for c_idx, cell in enumerate(vals_l):
                item = QTableWidgetItem(cell)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.leaderboard_table.setItem(idx, c_idx, item)

    def _confirm_reset(self):
        reply = QMessageBox.question(
            self,
            "İstatistikleri Sıfırla",
            "Tüm istatistikler, oyun geçmişi ve başarılar kalıcı olarak silinecek.\n"
            "Devam etmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.main_window.db.reset_statistics()
            self.refresh()

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        self.title_lbl.setStyleSheet(f"color: {t['accent']}; background: transparent;")
        for card in self._stat_cards:
            card.refresh_theme()
        for frame in self._progress_frames:
            frame.setStyleSheet(
                f"QFrame {{ background-color: {t['bg_card']}; border: 1px solid {t['border']}; border-radius: 10px; }}"
            )
        for bar, _, _, color in self._progress_bars:
            bar.setStyleSheet(
                f"QProgressBar {{ background-color: {t['bg_surface']}; border-radius: 6px; border: none; }}"
                f"QProgressBar::chunk {{ background-color: {color}; border-radius: 6px; }}"
            )
        self.reset_btn.setStyleSheet(
            f"QPushButton {{ background-color: {t['error']}; color: #ffffff; border: none; "
            f"border-radius: 8px; padding: 8px 20px; font-weight: bold; }}"
        )
        self.mode_chart.update()
        self.trend_chart.update()
