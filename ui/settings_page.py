"""
Ayarlar sayfası - SÖZLÜK USTASI
SettingsPage(QWidget) – tema, ses efektleri, soru süresi, istatistik sıfırlama,
TDK veri kaynağı durumu ve Uygulama Hakkında bölümü.
"""

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QCheckBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)

from ui.theme import ThemeManager


class _TDKCheckWorker(QThread):
    finished_status = pyqtSignal(dict)

    def __init__(self, tdk_manager):
        super().__init__()
        self.tdk_manager = tdk_manager

    def run(self):
        status = self.tdk_manager.check_source_status()
        self.finished_status.emit(status)


class SettingsPage(QWidget):
    """Uygulama ayarları ve hakkında sayfası."""

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._frames: list[QFrame] = []
        self._check_worker: _TDKCheckWorker | None = None
        self._build_ui()
        self.refresh_theme()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 24, 32, 24)
        root.setSpacing(14)

        # ---- Üst başlık ----
        header = QHBoxLayout()
        self.back_btn = QPushButton("← Ana Menü")
        self.back_btn.setFixedWidth(120)
        self.back_btn.clicked.connect(self.main_window.show_home)

        self.title_lbl = QLabel("⚙️ Ayarlar")
        self.title_lbl.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        self.title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        spacer = QWidget()
        spacer.setFixedWidth(120)

        header.addWidget(self.back_btn)
        header.addStretch()
        header.addWidget(self.title_lbl)
        header.addStretch()
        header.addWidget(spacer)
        root.addLayout(header)

        # ---- Kaydırılabilir içerik ----
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        content = QVBoxLayout(container)
        content.setContentsMargins(4, 4, 12, 4)
        content.setSpacing(14)

        # 1. Tema Ayarları
        theme_card = self._make_card()
        tl = QVBoxLayout(theme_card)
        tl.setContentsMargins(20, 16, 20, 16)
        tl.setSpacing(10)
        tl.addWidget(self._section_label("Görünüm ve Tema"))

        theme_row = QHBoxLayout()
        theme_row.setSpacing(12)
        self.btn_dark = QPushButton("🌙  Koyu Tema")
        self.btn_dark.setFixedHeight(44)
        self.btn_dark.clicked.connect(lambda: self._on_theme_selected("dark"))

        self.btn_light = QPushButton("☀️  Açık Tema")
        self.btn_light.setFixedHeight(44)
        self.btn_light.clicked.connect(lambda: self._on_theme_selected("light"))

        theme_row.addWidget(self.btn_dark)
        theme_row.addWidget(self.btn_light)
        tl.addLayout(theme_row)
        content.addWidget(theme_card)

        # 2. Ses ve Zamanlayıcı Ayarları
        game_card = self._make_card()
        gl = QVBoxLayout(game_card)
        gl.setContentsMargins(20, 16, 20, 16)
        gl.setSpacing(14)
        gl.addWidget(self._section_label("Yarışma Tercihleri"))

        sound_row = QHBoxLayout()
        sound_lbl = QLabel("Ses Efektleri (doğru, yanlış, bonus ve başarı sesleri)")
        self.sound_checkbox = QCheckBox("Ses efektlerini etkinleştir")
        self.sound_checkbox.stateChanged.connect(self._on_sound_toggled)
        self.btn_test_sound = QPushButton("🔊 Test Et")
        self.btn_test_sound.setFixedWidth(100)
        self.btn_test_sound.clicked.connect(lambda: self.main_window.sound_manager.play("bonus"))
        sound_row.addWidget(sound_lbl, stretch=1)
        sound_row.addWidget(self.sound_checkbox)
        sound_row.addWidget(self.btn_test_sound)
        gl.addLayout(sound_row)

        time_row = QHBoxLayout()
        time_lbl = QLabel("Soru Başına Süre (varsayılan: 10 saniye)")
        self.time_spin = QSpinBox()
        self.time_spin.setRange(5, 30)
        self.time_spin.setSuffix(" saniye")
        self.time_spin.setFixedWidth(130)
        self.time_spin.valueChanged.connect(self._on_time_changed)
        time_row.addWidget(time_lbl, stretch=1)
        time_row.addWidget(self.time_spin)
        gl.addLayout(time_row)

        player_row = QHBoxLayout()
        player_lbl = QLabel("Oyuncu Adı (Liderlik Tablosu için)")
        self.player_input = QLineEdit()
        self.player_input.setPlaceholderText("Oyuncu")
        self.player_input.setMaxLength(32)
        self.player_input.setFixedWidth(200)
        self.player_input.textChanged.connect(self._on_player_name_changed)
        player_row.addWidget(player_lbl, stretch=1)
        player_row.addWidget(self.player_input)
        gl.addLayout(player_row)
        content.addWidget(game_card)

        # 3. TDK Veri Kaynağı Durumu
        tdk_card = self._make_card()
        tdkl = QVBoxLayout(tdk_card)
        tdkl.setContentsMargins(20, 16, 20, 16)
        tdkl.setSpacing(8)
        tdkl.addWidget(self._section_label("TDK Sözlük Veri Sistemi"))

        self.tdk_status_lbl = QLabel("Durum: Çevrimdışı TDK Sözlük Veritabanı Aktif")
        self.tdk_status_lbl.setWordWrap(True)
        self.tdk_detail_lbl = QLabel(
            "Kelime verileri TDK Güncel Türkçe Sözlük (sozluk.gov.tr) esas alınarak "
            "yerel JSON ve SQLite veritabanında saklanmaktadır."
        )
        self.tdk_detail_lbl.setWordWrap(True)

        tdk_btn_row = QHBoxLayout()
        tdk_btn_row.setSpacing(10)
        self.btn_check_tdk = QPushButton("🌐 TDK Kaynağına Erişimi Kontrol Et")
        self.btn_check_tdk.clicked.connect(self._check_tdk_source)
        self.btn_import_words = QPushButton("📥 Kelime Paketi Yükle (JSON / CSV)")
        self.btn_import_words.clicked.connect(self._import_word_pack)
        tdk_btn_row.addWidget(self.btn_check_tdk)
        tdk_btn_row.addWidget(self.btn_import_words)
        tdk_btn_row.addStretch()

        tdkl.addWidget(self.tdk_status_lbl)
        tdkl.addWidget(self.tdk_detail_lbl)
        tdkl.addLayout(tdk_btn_row)
        content.addWidget(tdk_card)

        # 4. Veri Yönetimi (İstatistik Sıfırlama)
        data_card = self._make_card()
        dl = QHBoxLayout(data_card)
        dl.setContentsMargins(20, 16, 20, 16)
        dl.setSpacing(12)
        reset_info = QVBoxLayout()
        reset_info.addWidget(self._section_label("İstatistik ve Başarı Verileri"))
        self.reset_desc = QLabel(
            "Tüm yarışma geçmişi, puan kayıtları ve kazanılan başarılar kalıcı olarak silinir."
        )
        self.reset_desc.setWordWrap(True)
        reset_info.addWidget(self.reset_desc)

        self.btn_reset_stats = QPushButton("🗑️ İstatistikleri Sıfırla")
        self.btn_reset_stats.setFixedHeight(40)
        self.btn_reset_stats.clicked.connect(self._confirm_reset)
        dl.addLayout(reset_info, stretch=1)
        dl.addWidget(self.btn_reset_stats)
        content.addWidget(data_card)

        # 5. Uygulama Hakkında
        about_card = self._make_card()
        al = QVBoxLayout(about_card)
        al.setContentsMargins(20, 16, 20, 16)
        al.setSpacing(6)
        al.addWidget(self._section_label("Uygulama Hakkında"))
        self.about_lbl = QLabel(
            "SÖZLÜK USTASI (v1.0) — Türk Dili ve Edebiyatı dersi için geliştirilmiş "
            "eğitici masaüstü kelime bilgi yarışmasıdır.\n\n"
            "• Teknolojiler: Python 3, PyQt6, SQLite, JSON, Requests\n"
            "• Kaynak: TDK Güncel Türkçe Sözlük (https://sozluk.gov.tr)\n"
            "• Özellikler: Kelime Anlamı ve Doğru Yazılış yarışmaları, Öğrenme Modu, "
            "Seri/Bonus puan sistemi, grafikli istatistikler ve başarı rozetleri."
        )
        self.about_lbl.setWordWrap(True)
        al.addWidget(self.about_lbl)
        content.addWidget(about_card)

        content.addStretch()
        scroll.setWidget(container)
        root.addWidget(scroll, stretch=1)

    def _make_card(self) -> QFrame:
        f = QFrame()
        self._frames.append(f)
        return f

    @staticmethod
    def _section_label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        return lbl

    def refresh(self):
        settings = self.main_window.db.get_settings()
        self.sound_checkbox.blockSignals(True)
        self.sound_checkbox.setChecked(bool(settings.get("sound_enabled", 1)))
        self.sound_checkbox.blockSignals(False)

        self.time_spin.blockSignals(True)
        self.time_spin.setValue(int(settings.get("question_time", 10)))
        self.time_spin.blockSignals(False)

        self.player_input.blockSignals(True)
        self.player_input.setText(str(settings.get("player_name", "Oyuncu")))
        self.player_input.blockSignals(False)

        count = self.main_window.db.get_word_count()
        self.tdk_status_lbl.setText(
            f"Durum: Çevrimdışı veritabanında {count} doğrulanmış TDK kelimesi hazır."
        )
        self.refresh_theme()

    def _on_theme_selected(self, theme_name: str):
        self.main_window.apply_theme(theme_name)

    def _on_sound_toggled(self, state: int):
        enabled = 1 if state == Qt.CheckState.Checked.value else 0
        self.main_window.db.save_settings({"sound_enabled": enabled})
        self.main_window.sound_manager.set_enabled(bool(enabled))

    def _on_time_changed(self, value: int):
        self.main_window.db.save_settings({"question_time": int(value)})

    def _on_player_name_changed(self, text: str):
        name = text.strip() or "Oyuncu"
        self.main_window.db.save_settings({"player_name": name})

    def _check_tdk_source(self):
        self.btn_check_tdk.setEnabled(False)
        self.tdk_status_lbl.setText("TDK kaynağı (sozluk.gov.tr) kontrol ediliyor...")
        self._check_worker = _TDKCheckWorker(self.main_window.tdk_manager)
        self._check_worker.finished_status.connect(self._on_tdk_status_ready)
        self._check_worker.start()

    def _on_tdk_status_ready(self, status: dict):
        self.btn_check_tdk.setEnabled(True)
        icon = "✅" if status.get("reachable") else "⚠️"
        self.tdk_status_lbl.setText(f"{icon} {status.get('status_text', '')}")
        self.tdk_detail_lbl.setText(status.get("detail", ""))

    def _import_word_pack(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Kelime Paketi Seç",
            "",
            "Kelime Dosyaları (*.json *.json.gz *.csv);;Tüm Dosyalar (*)",
        )
        if not file_path:
            return
        if file_path.lower().endswith(".csv"):
            imported = self.main_window.word_manager.load_words_from_csv(file_path, update_existing=False)
        else:
            imported = self.main_window.word_manager.load_words_from_json(file_path, update_existing=False)

        total = self.main_window.db.get_word_count()
        self.tdk_status_lbl.setText(
            f"Durum: Çevrimdışı veritabanında {total:,} doğrulanmış TDK kelimesi hazır.".replace(",", ".")
        )
        if imported > 0:
            QMessageBox.information(
                self,
                "Kelime Paketi Yüklendi",
                f"Dosyadan {imported} kelime işlendi.\nVeritabanındaki toplam kelime sayısı: {total}",
            )
        else:
            QMessageBox.warning(
                self,
                "İçe Aktarma Başarısız",
                "Seçilen dosyadan geçerli kelime okunamadı. Lütfen JSON veya UTF-8 CSV biçimini kontrol edin.",
            )

    def _confirm_reset(self):
        reply = QMessageBox.question(
            self,
            "İstatistikleri Sıfırla",
            "Tüm istatistikler, oyun geçmişi ve kazanılan başarılar kalıcı olarak silinecek.\n"
            "Devam etmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.main_window.db.reset_statistics()
            QMessageBox.information(
                self, "Bilgi", "Tüm istatistikler ve başarılar başarıyla sıfırlandı."
            )

    def refresh_theme(self):
        t = ThemeManager.get_theme()
        self.title_lbl.setStyleSheet(f"color: {t['accent']}; background: transparent;")
        self.tdk_detail_lbl.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
        self.reset_desc.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")
        self.about_lbl.setStyleSheet(f"color: {t['text_secondary']}; background: transparent;")

        for f in self._frames:
            f.setStyleSheet(
                f"QFrame {{ background-color: {t['bg_card']}; border: 1px solid {t['border']}; border-radius: 12px; }}"
            )

        current = ThemeManager.current_theme
        for name, btn in [("dark", self.btn_dark), ("light", self.btn_light)]:
            if name == current:
                btn.setStyleSheet(
                    f"QPushButton {{ background-color: {t['accent']}; color: #ffffff; "
                    f"border: none; border-radius: 8px; font-weight: bold; }}"
                )
            else:
                btn.setStyleSheet("")

        self.btn_reset_stats.setStyleSheet(
            f"QPushButton {{ background-color: {t['error']}; color: #ffffff; border: none; "
            f"border-radius: 8px; padding: 8px 18px; font-weight: bold; }}"
        )
