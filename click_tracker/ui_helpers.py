"""Shared formatting, font, and theming helpers for Click Tracker UI dialogs."""

from __future__ import annotations

import ctypes
from functools import lru_cache
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFontDatabase, QIcon, QPainter, QPixmap

from .storage import DEFAULT_FONTS, LanguageCode, normalize_fonts
from .themes import ThemePalette


def format_count(value: int) -> str:
    """Format integer with space thousands separator for crisp display."""
    return f"{max(0, int(value)):,}".replace(",", " ")


_FONT_WRITING_SYSTEMS: dict[str, QFontDatabase.WritingSystem] = {
    "ru": QFontDatabase.WritingSystem.Cyrillic,
    "en": QFontDatabase.WritingSystem.Latin,
    "ja": QFontDatabase.WritingSystem.Japanese,
}


@lru_cache(maxsize=8)
def available_fonts_for_language(lang: LanguageCode) -> list[str]:
    """Return sorted system-installed font families supporting the target language."""
    ws = _FONT_WRITING_SYSTEMS.get(lang, QFontDatabase.WritingSystem.Latin)
    families = [f for f in QFontDatabase.families(ws) if f and not f.startswith("@")]
    default_font = DEFAULT_FONTS.get(lang, "Segoe UI")
    if default_font not in families and QFontDatabase.hasFamily(default_font):
        families.insert(0, default_font)
    elif not families:
        families = [default_font]
    return sorted(dict.fromkeys(families), key=lambda name: (name != default_font, name.lower()))


def resolved_font_family(lang: str, fonts: dict[str, str] | None = None) -> str:
    """Return the active font family for ``lang``, falling back to defaults."""
    normalized = normalize_fonts(fonts)
    return normalized.get(lang, DEFAULT_FONTS.get(lang, "Segoe UI"))


def ui_font_css(lang: str, fonts: dict[str, str] | None = None) -> str:
    """Return CSS font-family prioritizing the configured font for ``lang``."""
    chosen = resolved_font_family(lang, fonts).replace('"', "'")
    if lang == "ja":
        fallbacks = ["Yu Gothic UI", "Yu Gothic", "MS PGothic", "Segoe UI", "sans-serif"]
    else:
        fallbacks = ["Segoe UI", "Yu Gothic UI", "Yu Gothic", "sans-serif"]
    ordered = [chosen] + [f for f in fallbacks if f != chosen]
    quoted = [f if f == "sans-serif" else f'"{f}"' for f in ordered]
    return ", ".join(quoted)


def apply_windows_titlebar_theme(hwnd: int, is_dark: bool) -> None:
    """Sync Windows 10/11 native title bar dark/light mode via DWM."""
    if sys.platform != "win32" or not hwnd:
        return
    try:
        dwmapi = ctypes.windll.dwmapi
        value = ctypes.c_int(1 if is_dark else 0)
        res = dwmapi.DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(value), ctypes.sizeof(value)
        )
        if res != 0:
            dwmapi.DwmSetWindowAttribute(
                hwnd, 19, ctypes.byref(value), ctypes.sizeof(value)
            )
    except Exception:
        pass


@lru_cache(maxsize=512)
def build_color_dot_icon(hex_color: str) -> QIcon:
    """Create a small 12x12 color dot icon for theme rows."""
    pix = QPixmap(12, 12)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(hex_color))
    painter.drawEllipse(1, 1, 10, 10)
    painter.end()
    return QIcon(pix)


def base_dialog_stylesheet(p: ThemePalette, font_css: str) -> str:
    """Shared QSS stylesheet for secondary Click Tracker dialogs."""
    return f"""
        QDialog {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p.window_bg}, stop:1 {p.window_bg_alt});
            color: {p.text_primary};
            font-family: {font_css};
        }}
        QDialog QLabel, QDialog QPushButton, QDialog QCheckBox, QDialog QLineEdit {{
            font-family: {font_css};
        }}
        QLabel {{
            color: {p.text_primary};
            font-size: 13px;
        }}
        QLabel#SectionLabel {{
            font-weight: 700;
            font-size: 13px;
        }}
        QLabel#MutedLabel {{
            color: {p.text_secondary};
            font-size: 12px;
        }}
        QFrame#Card {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p.card_bg}, stop:1 {p.card_bg_alt});
            border: 1px solid {p.card_border};
            border-radius: 10px;
        }}
        QFrame#HeroCard {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p.card_bg}, stop:1 {p.card_bg_alt});
            border: none;
            border-radius: 10px;
        }}
        QLineEdit {{
            background-color: {p.card_bg};
            color: {p.text_primary};
            border: 1px solid {p.button_border};
            border-radius: 8px;
            padding: 6px 10px;
            font-size: 12px;
        }}
        QCheckBox {{
            color: {p.text_primary};
            font-size: 12px;
            spacing: 6px;
        }}
        QTableWidget, QListWidget {{
            background-color: {p.card_bg};
            color: {p.text_primary};
            border: 1px solid {p.card_border};
            border-radius: 10px;
            gridline-color: {p.card_border};
            font-size: 12px;
        }}
        QHeaderView::section {{
            background-color: {p.window_bg};
            color: {p.text_secondary};
            border: none;
            border-bottom: 1px solid {p.card_border};
            padding: 5px 6px;
            font-size: 11px;
            font-weight: 600;
        }}
        QProgressBar {{
            background-color: {p.progress_bg};
            border: none;
            border-radius: 3px;
        }}
        QProgressBar::chunk {{
            background-color: {p.progress_fill};
            border-radius: 3px;
        }}
        QPushButton {{
            background-color: {p.button_bg};
            color: {p.text_primary};
            border: 1px solid {p.button_border};
            border-radius: 8px;
            padding: 6px 12px;
            font-size: 12px;
            font-weight: 600;
        }}
        QPushButton:hover {{
            background-color: {p.button_hover};
        }}
        QPushButton:disabled {{
            opacity: 0.45;
        }}
        QPushButton#PrimaryButton {{
            background-color: {p.accent};
            color: {p.accent_text};
            border: 1px solid {p.accent};
        }}
        QPushButton#PrimaryButton:hover {{
            background-color: {p.accent_hover};
        }}
        QPushButton#DangerButton {{
            color: #DC2626;
        }}
    """
