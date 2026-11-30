"""
Tema sistemi - SÖZLÜK USTASI
Koyu ve Açık masaüstü temaları için renk paletleri ve global QSS yönetimi.
"""

DARK_THEME = {
    "name": "dark",
    "bg_primary": "#141824",
    "bg_secondary": "#1c2233",
    "bg_card": "#232b40",
    "bg_surface": "#181d2b",
    "card_hover": "#2c3650",
    "accent": "#e94560",
    "accent_hover": "#ff657f",
    "accent_soft": "#3a1e2e",
    "secondary_accent": "#4f8cff",
    "text_primary": "#eef2f7",
    "text_secondary": "#9aa6bd",
    "success": "#2fb36d",
    "success_bg": "#163326",
    "error": "#e5484d",
    "error_bg": "#361a1e",
    "warning": "#f59e0b",
    "warning_bg": "#362a14",
    "border": "#2d3752",
    "badge_bg": "#1e3254",
    "badge_fg": "#8ab4f8",
}

LIGHT_THEME = {
    "name": "light",
    "bg_primary": "#f3f6fb",
    "bg_secondary": "#ffffff",
    "bg_card": "#ffffff",
    "bg_surface": "#e9eef7",
    "card_hover": "#edf2fc",
    "accent": "#2b59c3",
    "accent_hover": "#3d6ee0",
    "accent_soft": "#e5edff",
    "secondary_accent": "#0f766e",
    "text_primary": "#182032",
    "text_secondary": "#5c6880",
    "success": "#1f8f52",
    "success_bg": "#e4f5ec",
    "error": "#cc2f35",
    "error_bg": "#fdeaea",
    "warning": "#d97706",
    "warning_bg": "#fef3c7",
    "border": "#d4dce9",
    "badge_bg": "#e6eefc",
    "badge_fg": "#2b59c3",
}


class ThemeManager:
    """Uygulama geneli tema yönetimi."""

    current_theme: str = "dark"

    @classmethod
    def get_theme(cls) -> dict:
        if cls.current_theme == "light":
            return LIGHT_THEME
        return DARK_THEME

    @classmethod
    def set_theme(cls, name: str) -> None:
        if name in ("dark", "light"):
            cls.current_theme = name

    @classmethod
    def get_stylesheet(cls, theme_name: str = None) -> str:
        t = LIGHT_THEME if theme_name == "light" else (DARK_THEME if theme_name == "dark" else cls.get_theme())
        return f"""
QMainWindow, QStackedWidget {{
    background-color: {t['bg_primary']};
    color: {t['text_primary']};
}}
QWidget {{
    background-color: transparent;
    color: {t['text_primary']};
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}}
QPushButton {{
    background-color: {t['bg_secondary']};
    color: {t['text_primary']};
    border: 1px solid {t['border']};
    border-radius: 8px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: {t['card_hover']};
    border-color: {t['accent']};
}}
QPushButton:pressed {{
    background-color: {t['accent']};
    color: #ffffff;
}}
QPushButton:disabled {{
    background-color: {t['bg_surface']};
    color: {t['text_secondary']};
    border-color: {t['border']};
}}
QPushButton[class="accent"] {{
    background-color: {t['accent']};
    color: #ffffff;
    border: none;
}}
QPushButton[class="accent"]:hover {{
    background-color: {t['accent_hover']};
}}
QPushButton[class="success"] {{
    background-color: {t['success']};
    color: #ffffff;
    border: none;
}}
QPushButton[class="danger"] {{
    background-color: {t['error']};
    color: #ffffff;
    border: none;
}}
QLabel {{
    background-color: transparent;
    color: {t['text_primary']};
}}
QFrame[class="card"] {{
    background-color: {t['bg_card']};
    border: 1px solid {t['border']};
    border-radius: 12px;
}}
QFrame[class="surface"] {{
    background-color: {t['bg_surface']};
    border: 1px solid {t['border']};
    border-radius: 10px;
}}
QScrollArea {{
    background-color: transparent;
    border: none;
}}
QScrollBar:vertical {{
    background-color: {t['bg_surface']};
    width: 8px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical {{
    background-color: {t['border']};
    border-radius: 4px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background-color: {t['accent']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QComboBox, QSpinBox {{
    background-color: {t['bg_secondary']};
    color: {t['text_primary']};
    border: 1px solid {t['border']};
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 13px;
}}
QComboBox:hover, QSpinBox:hover {{
    border-color: {t['accent']};
}}
QComboBox QAbstractItemView {{
    background-color: {t['bg_secondary']};
    color: {t['text_primary']};
    border: 1px solid {t['border']};
    selection-background-color: {t['accent']};
    selection-color: #ffffff;
    outline: none;
}}
QTabWidget::pane {{
    border: 1px solid {t['border']};
    border-radius: 10px;
    background-color: {t['bg_secondary']};
}}
QTabBar::tab {{
    background-color: {t['bg_surface']};
    color: {t['text_secondary']};
    border: 1px solid {t['border']};
    border-bottom: none;
    padding: 8px 18px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 4px;
    font-weight: 600;
}}
QTabBar::tab:selected {{
    background-color: {t['accent']};
    color: #ffffff;
    border-color: {t['accent']};
}}
QTableWidget {{
    background-color: {t['bg_secondary']};
    alternate-background-color: {t['bg_surface']};
    gridline-color: {t['border']};
    border: none;
    color: {t['text_primary']};
}}
QHeaderView::section {{
    background-color: {t['bg_surface']};
    color: {t['text_primary']};
    padding: 7px;
    border: none;
    border-bottom: 1px solid {t['border']};
    font-weight: bold;
}}
"""
