"""Taskbar-pinned click counter widget and expandable details panel."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import sys
import time
from typing import Callable

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QRect,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QCloseEvent,
    QColor,
    QCursor,
    QFont,
    QFontDatabase,
    QIcon,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QStyledItemDelegate,
    QSystemTrayIcon,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .achievements import ACHIEVEMENTS, evaluate_achievements
from .anime_sprites import AnimeSpriteBank, list_custom_icons
from .autostart import is_autostart_enabled, set_autostart_enabled
from .dialogs import (
    AchievementsDialog,
    CustomIconsDialog,
    DailyActivityChart,
    ThemeGalleryDialog,
)
from .effects import EffectCard
from .i18n import short_source_label, source_label, tr
from .storage import (
    DEFAULT_FONTS,
    VALID_ANCHORS,
    VALID_ANIME_FILTERS,
    VALID_LANGUAGES,
    VALID_SOURCES,
    AppState,
    LanguageCode,
    StageSource,
    StateStore,
    TaskbarAnchor,
    average_daily_clicks,
    compute_streak,
    normalize_app_clicks,
    normalize_fonts,
    recent_daily_series,
    top_apps,
)
from .themes import (
    DEFAULT_STAGES,
    ThemePalette,
    ThemeStage,
    build_uniform_thresholds,
    default_thresholds,
    interpolate_palette,
    normalize_thresholds,
    resolve_stage,
)
from .tracker import ClickRateTracker, ComboSnapshot, ComboTracker, GlobalClickMonitor
from .ui_helpers import (
    apply_windows_titlebar_theme,
    available_fonts_for_language,
    build_color_dot_icon,
    format_count,
    resolved_font_family,
    ui_font_css,
)


def detect_taskbar_rect() -> QRect:
    """Return the Windows taskbar bounding rectangle in Qt logical coordinates."""
    screen = QApplication.primaryScreen()
    if screen is None:
        return QRect(0, 1032, 1920, 48)

    geo = screen.geometry()
    avail = screen.availableGeometry()

    if avail.bottom() < geo.bottom():
        return QRect(
            geo.left(),
            avail.bottom() + 1,
            geo.width(),
            geo.bottom() - avail.bottom(),
        )
    if avail.top() > geo.top():
        return QRect(
            geo.left(),
            geo.top(),
            geo.width(),
            avail.top() - geo.top(),
        )
    if avail.right() < geo.right():
        return QRect(
            avail.right() + 1,
            geo.top(),
            geo.right() - avail.right(),
            geo.height(),
        )
    if avail.left() > geo.left():
        return QRect(
            geo.left(),
            geo.top(),
            avail.left() - geo.left(),
            geo.height(),
        )
    return QRect(geo.left(), geo.bottom() - 47, geo.width(), 48)


_WINEVENTPROC = (
    ctypes.WINFUNCTYPE(
        None,
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.HWND,
        wintypes.LONG,
        wintypes.LONG,
        wintypes.DWORD,
        wintypes.DWORD,
    )
    if sys.platform == "win32"
    else None
)


def _configure_win32_user32():
    """Return user32 with explicit 64-bit-safe argtypes for window & hook APIs."""
    user32 = ctypes.windll.user32
    if not getattr(user32, "_click_tracker_configured", False):
        user32.SetWindowPos.argtypes = [
            wintypes.HWND,
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_uint,
        ]
        user32.SetWindowPos.restype = wintypes.BOOL
        user32.GetWindow.argtypes = [wintypes.HWND, ctypes.c_uint]
        user32.GetWindow.restype = wintypes.HWND
        user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
        user32.FindWindowW.restype = wintypes.HWND
        user32.GetForegroundWindow.argtypes = []
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetClassNameW.restype = ctypes.c_int
        user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        user32.GetWindowRect.restype = wintypes.BOOL
        user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.GetWindowLongW.restype = ctypes.c_long
        user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        user32.SetWindowLongW.restype = ctypes.c_long
        user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
        user32.GetCursorPos.restype = wintypes.BOOL
        user32.WindowFromPoint.argtypes = [wintypes.POINT]
        user32.WindowFromPoint.restype = wintypes.HWND
        user32.GetAncestor.argtypes = [wintypes.HWND, ctypes.c_uint]
        user32.GetAncestor.restype = wintypes.HWND
        user32.GetWindowThreadProcessId.argtypes = [
            wintypes.HWND,
            ctypes.POINTER(wintypes.DWORD),
        ]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        if _WINEVENTPROC is not None:
            user32.SetWinEventHook.argtypes = [
                wintypes.DWORD,
                wintypes.DWORD,
                wintypes.HMODULE,
                _WINEVENTPROC,
                wintypes.DWORD,
                wintypes.DWORD,
                wintypes.DWORD,
            ]
            user32.SetWinEventHook.restype = wintypes.HANDLE
            user32.UnhookWinEvent.argtypes = [wintypes.HANDLE]
            user32.UnhookWinEvent.restype = wintypes.BOOL
        user32._click_tracker_configured = True
    return user32


_SELF_PID = os.getpid()
_PID_APP_CACHE: dict[int, tuple[str, float]] = {}
_APP_NAME_ALIASES: dict[str, str] = {
    "chrome": "Chrome",
    "msedge": "Edge",
    "firefox": "Firefox",
    "opera": "Opera",
    "brave": "Brave",
    "vivaldi": "Vivaldi",
    "yandex": "Yandex Browser",
    "browser": "Browser",
    "code": "VS Code",
    "cursor": "Cursor",
    "antigravity": "Antigravity",
    "devenv": "Visual Studio",
    "pycharm64": "PyCharm",
    "idea64": "IntelliJ IDEA",
    "explorer": "Explorer",
    "telegram": "Telegram",
    "discord": "Discord",
    "steam": "Steam",
    "steamwebhelper": "Steam",
    "spotify": "Spotify",
    "obs64": "OBS Studio",
    "windowsterminal": "Terminal",
    "powershell": "PowerShell",
    "pwsh": "PowerShell",
    "cmd": "CMD",
    "notepad": "Notepad",
    "notepad++": "Notepad++",
    "cs2": "CS2",
    "dota2": "Dota 2",
    "valorant-win64-shipping": "VALORANT",
}


def friendly_app_name(exe_stem: str) -> str:
    """Convert an executable stem (e.g. 'chrome', 'Code') into a clean app label."""
    cleaned = exe_stem.strip()
    if not cleaned:
        return ""
    low = cleaned.lower()
    if low in _APP_NAME_ALIASES:
        return _APP_NAME_ALIASES[low]
    if low.endswith(".exe"):
        low = low[:-4]
        cleaned = cleaned[:-4]
    if low in _APP_NAME_ALIASES:
        return _APP_NAME_ALIASES[low]
    return cleaned.replace("_", " ").capitalize() if cleaned.islower() else cleaned


def _configure_win32_kernel32():
    kernel32 = ctypes.windll.kernel32
    if not getattr(kernel32, "_click_tracker_configured", False):
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.QueryFullProcessImageNameW.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            wintypes.LPWSTR,
            ctypes.POINTER(wintypes.DWORD),
        ]
        kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        kernel32._click_tracker_configured = True
    return kernel32


def detect_active_app_name() -> str | None:
    """Resolve the process display name of the window under cursor/focus via fast PID cache."""
    if sys.platform != "win32":
        return None
    try:
        user32 = _configure_win32_user32()
        pt = wintypes.POINT()
        hwnd = None
        if user32.GetCursorPos(ctypes.byref(pt)):
            target = user32.WindowFromPoint(pt)
            if target:
                GA_ROOT = 2
                hwnd = user32.GetAncestor(target, GA_ROOT) or target
        if not hwnd:
            hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None

        pid_val = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid_val))
        pid = int(pid_val.value)
        if pid <= 0 or pid == _SELF_PID:
            return None

        now = time.monotonic()
        cached = _PID_APP_CACHE.get(pid)
        if cached is not None and (now - cached[1]) < 60.0:
            return cached[0]

        kernel32 = _configure_win32_kernel32()
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        proc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not proc:
            return None
        try:
            size = wintypes.DWORD(260)
            buf = ctypes.create_unicode_buffer(260)
            if not kernel32.QueryFullProcessImageNameW(proc, 0, buf, ctypes.byref(size)):
                return None
            name = friendly_app_name(Path(buf.value).stem)
            if not name:
                return None
            if len(_PID_APP_CACHE) >= 256:
                _PID_APP_CACHE.clear()
            _PID_APP_CACHE[pid] = (name, now)
            return name
        finally:
            kernel32.CloseHandle(proc)
    except Exception:
        return None


def apply_no_activate_style(hwnd: int) -> None:
    """Prevent the taskbar widget from stealing window activation on click."""
    if sys.platform != "win32" or not hwnd:
        return
    try:
        user32 = _configure_win32_user32()
        GWL_EXSTYLE = -20
        WS_EX_NOACTIVATE = 0x08000000
        ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if (ex & WS_EX_NOACTIVATE) == 0:
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex | WS_EX_NOACTIVATE)
    except Exception:
        pass


def _is_taskbar_above(user32, hwnd: int) -> bool:
    """Return True if Shell_TrayWnd currently sits higher in Z-order than hwnd."""
    GW_HWNDPREV = 3
    cur = user32.GetWindow(wintypes.HWND(hwnd), GW_HWNDPREV)
    cls_buf = ctypes.create_unicode_buffer(64)
    steps = 0
    while cur and steps < 80:
        user32.GetClassNameW(cur, cls_buf, 64)
        if cls_buf.value in ("Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
            return True
        cur = user32.GetWindow(cur, GW_HWNDPREV)
        steps += 1
    return False


def _is_foreground_fullscreen() -> bool:
    """Return True if a borderless fullscreen app covers the entire primary screen."""
    if sys.platform != "win32":
        return False
    try:
        user32 = _configure_win32_user32()
        fg = user32.GetForegroundWindow()
        if not fg:
            return False

        cls_buf = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(fg, cls_buf, 64)
        if cls_buf.value in ("Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW"):
            return False

        GWL_STYLE = -16
        WS_CAPTION = 0x00C00000
        style = user32.GetWindowLongW(fg, GWL_STYLE)
        if (style & WS_CAPTION) == WS_CAPTION:
            return False

        rect = wintypes.RECT()
        if not user32.GetWindowRect(fg, ctypes.byref(rect)):
            return False

        screen = QApplication.primaryScreen()
        if screen is None:
            return False
        dpr = screen.devicePixelRatio() or 1.0
        geo = screen.geometry()
        sw = int(round(geo.width() * dpr))
        sh = int(round(geo.height() * dpr))
        return (
            rect.left <= 0
            and rect.top <= 0
            and (rect.right - rect.left) >= sw
            and (rect.bottom - rect.top) >= sh
        )
    except Exception:
        return False


def raise_above_taskbar(
    hwnd: int,
    force: bool = False,
    respect_fullscreen: bool = True,
) -> bool:
    """Keep the widget above the Windows taskbar without flicker or focus steal."""
    if sys.platform != "win32" or not hwnd:
        return False
    if respect_fullscreen and _is_foreground_fullscreen():
        return False
    try:
        user32 = _configure_win32_user32()
        if not force and not _is_taskbar_above(user32, hwnd):
            return True

        HWND_TOPMOST = wintypes.HWND(-1)
        HWND_NOTOPMOST = wintypes.HWND(-2)
        # Non-blocking & skip owner-chain Z-order thrashing during other windows' focus changes
        FLAGS = 0x0001 | 0x0002 | 0x0010 | 0x0200 | 0x4000
        ok = bool(user32.SetWindowPos(wintypes.HWND(hwnd), HWND_TOPMOST, 0, 0, 0, 0, FLAGS))
        if force and _is_taskbar_above(user32, hwnd):
            user32.SetWindowPos(wintypes.HWND(hwnd), HWND_NOTOPMOST, 0, 0, 0, 0, FLAGS)
            ok = bool(user32.SetWindowPos(wintypes.HWND(hwnd), HWND_TOPMOST, 0, 0, 0, 0, FLAGS))
        return ok
    except Exception:
        return False


def build_tray_icon(accent_hex: str, paused: bool = False) -> QIcon:
    """Render a clean vector-like tray icon colored with the active theme accent."""
    size = 64
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    color = QColor("#94A3B8" if paused else accent_hex)
    painter.setBrush(color)
    painter.setPen(QPen(QColor("#FFFFFF"), 4))
    painter.drawEllipse(QRect(6, 6, size - 12, size - 12))

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#FFFFFF"))
    if paused:
        painter.drawRoundedRect(22, 20, 7, 24, 2, 2)
        painter.drawRoundedRect(35, 20, 7, 24, 2, 2)
    else:
        painter.drawEllipse(QPoint(size // 2, size // 2), 9, 9)

    painter.end()
    return QIcon(pixmap)


class ThresholdSpinDelegate(QStyledItemDelegate):
    """Spinbox editor delegate for editing individual theme click thresholds."""

    def createEditor(self, parent, option, index):  # type: ignore[override]
        spin = QSpinBox(parent)
        spin.setRange(max(1, index.row()), 10_000_000)
        spin.setSingleStep(10)
        return spin

    def setEditorData(self, editor: QSpinBox, index) -> None:  # type: ignore[override]
        val = index.model().data(index, Qt.ItemDataRole.EditRole)
        editor.setValue(int(val) if isinstance(val, (int, float)) else 1)

    def setModelData(self, editor: QSpinBox, model, index) -> None:  # type: ignore[override]
        editor.interpretText()
        model.setData(index, editor.value(), Qt.ItemDataRole.EditRole)


class StatCard(QFrame):
    """Compact clickable metric card."""

    clicked = Signal()

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("StatCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(2)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("StatTitle")

        self.value_label = QLabel("0")
        self.value_label.setObjectName("StatValue")

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)

    def set_title(self, title: str) -> None:
        self.title_label.setText(title)

    def set_active(self, active: bool) -> None:
        self.setProperty("active", active)
        self.style().unpolish(self)
        self.style().polish(self)

    def set_value(self, value: int) -> None:
        self.value_label.setText(format_count(value))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class SettingsDialog(QDialog):
    """Modal dialog for configuring appearance, positioning, fonts, backups, and 500 thresholds."""

    def __init__(
        self,
        state: AppState,
        palette: ThemePalette,
        on_reset_all: Callable[[], None],
        autostart_enabled: bool = False,
        on_open_custom_icons: Callable[[], None] | None = None,
        on_state_imported: Callable[[AppState], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setModal(True)
        self.setMinimumSize(540, 560)
        self.resize(580, 620)
        self._state = state
        self._palette = palette
        self._on_reset_all = on_reset_all
        self._on_open_custom_icons = on_open_custom_icons
        self._on_state_imported = on_state_imported
        self._lang: LanguageCode = state.language
        self._fonts: dict[str, str] = normalize_fonts(state.fonts)
        self._thresholds = normalize_thresholds(state.thresholds)
        self._updating_table = False
        self._updating_fonts = False
        self._table_lang_dirty = False
        self._base_styled = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        self.tabs = QTabWidget(self)
        self.tabs.setObjectName("SettingsTabs")
        self.tabs.currentChanged.connect(self._on_tab_changed)

        # --- Tab 1: General, Positioning, Fonts & Backups ---
        general_tab = QWidget()
        general_tab.setObjectName("GeneralTab")
        self.general_tab = general_tab
        gen_layout = QVBoxLayout(general_tab)
        gen_layout.setContentsMargins(10, 12, 10, 10)
        gen_layout.setSpacing(10)

        # Language selector
        lang_row = QHBoxLayout()
        self.lang_label = QLabel()
        self.lang_label.setObjectName("SectionLabel")
        self.lang_combo = QComboBox()
        self.lang_combo.addItem("Русский", "ru")
        self.lang_combo.addItem("English", "en")
        self.lang_combo.addItem("日本語", "ja")
        lang_idx = self.lang_combo.findData(self._lang)
        if lang_idx >= 0:
            self.lang_combo.setCurrentIndex(lang_idx)
        self.lang_combo.currentIndexChanged.connect(self._on_language_changed)
        self.lang_combo.setFixedWidth(150)
        lang_row.addWidget(self.lang_label, 1)
        lang_row.addWidget(self.lang_combo)
        gen_layout.addLayout(lang_row)

        # Counter source selector
        source_row = QHBoxLayout()
        self.source_label = QLabel()
        self.source_label.setObjectName("SectionLabel")
        self.source_combo = QComboBox()
        for key in VALID_SOURCES:
            self.source_combo.addItem(source_label(self._lang, key), key)
        src_idx = self.source_combo.findData(state.stage_source)
        if src_idx >= 0:
            self.source_combo.setCurrentIndex(src_idx)
        source_row.addWidget(self.source_label, 1)
        source_row.addWidget(self.source_combo, 1)
        gen_layout.addLayout(source_row)

        # Taskbar positioning & sizing
        self.position_title = QLabel()
        self.position_title.setObjectName("SectionLabel")
        gen_layout.addWidget(self.position_title)

        pos_grid = QGridLayout()
        pos_grid.setContentsMargins(0, 0, 0, 0)
        pos_grid.setHorizontalSpacing(10)
        pos_grid.setVerticalSpacing(6)

        self.anchor_label = QLabel()
        self.anchor_label.setObjectName("MutedLabel")
        self.anchor_combo = QComboBox()
        for anchor_key in VALID_ANCHORS:
            self.anchor_combo.addItem("", anchor_key)
        anc_idx = self.anchor_combo.findData(state.taskbar_anchor)
        if anc_idx >= 0:
            self.anchor_combo.setCurrentIndex(anc_idx)

        self.offset_label = QLabel()
        self.offset_label.setObjectName("MutedLabel")
        self.offset_spin = QSpinBox()
        self.offset_spin.setRange(0, 2500)
        self.offset_spin.setSingleStep(10)
        self.offset_spin.setValue(state.taskbar_right_offset)

        self.width_label = QLabel()
        self.width_label.setObjectName("MutedLabel")
        self.width_spin = QSpinBox()
        self.width_spin.setRange(200, 380)
        self.width_spin.setSingleStep(8)
        self.width_spin.setValue(state.widget_width)

        self.opacity_label = QLabel()
        self.opacity_label.setObjectName("MutedLabel")
        self.opacity_spin = QSpinBox()
        self.opacity_spin.setRange(50, 100)
        self.opacity_spin.setSingleStep(5)
        self.opacity_spin.setValue(state.widget_opacity)

        pos_grid.addWidget(self.anchor_label, 0, 0)
        pos_grid.addWidget(self.anchor_combo, 1, 0)
        pos_grid.addWidget(self.offset_label, 0, 1)
        pos_grid.addWidget(self.offset_spin, 1, 1)
        pos_grid.addWidget(self.width_label, 0, 2)
        pos_grid.addWidget(self.width_spin, 1, 2)
        pos_grid.addWidget(self.opacity_label, 0, 3)
        pos_grid.addWidget(self.opacity_spin, 1, 3)
        gen_layout.addLayout(pos_grid)

        # Behavior toggles & custom icons
        toggles_row = QHBoxLayout()
        self.anime_checkbox = QCheckBox()
        self.anime_checkbox.setChecked(state.show_anime_characters)
        self.custom_icons_btn = QPushButton()
        self.custom_icons_btn.setEnabled(on_open_custom_icons is not None)
        if on_open_custom_icons is not None:
            self.custom_icons_btn.clicked.connect(on_open_custom_icons)
        toggles_row.addWidget(self.anime_checkbox, 1)
        toggles_row.addWidget(self.custom_icons_btn)
        gen_layout.addLayout(toggles_row)

        toggles_row2 = QHBoxLayout()
        self.autostart_checkbox = QCheckBox()
        self.autostart_checkbox.setChecked(autostart_enabled)
        self.game_dnd_checkbox = QCheckBox()
        self.game_dnd_checkbox.setChecked(state.game_mode_dnd)
        toggles_row2.addWidget(self.autostart_checkbox, 1)
        toggles_row2.addWidget(self.game_dnd_checkbox, 1)
        gen_layout.addLayout(toggles_row2)

        # Character pack filter & tuning
        self.anime_section_title = QLabel()
        self.anime_section_title.setObjectName("SectionLabel")
        gen_layout.addWidget(self.anime_section_title)

        anime_grid = QGridLayout()
        anime_grid.setContentsMargins(0, 0, 0, 0)
        anime_grid.setHorizontalSpacing(10)
        anime_grid.setVerticalSpacing(4)

        self.anime_pack_label = QLabel()
        self.anime_pack_label.setObjectName("MutedLabel")
        self.anime_pack_combo = QComboBox()
        for pack_key in VALID_ANIME_FILTERS:
            self.anime_pack_combo.addItem("", pack_key)
        pack_idx = self.anime_pack_combo.findData(state.anime_pack_filter)
        if pack_idx >= 0:
            self.anime_pack_combo.setCurrentIndex(pack_idx)

        self.anime_scale_label = QLabel()
        self.anime_scale_label.setObjectName("MutedLabel")
        self.anime_scale_spin = QSpinBox()
        self.anime_scale_spin.setRange(60, 160)
        self.anime_scale_spin.setSingleStep(10)
        self.anime_scale_spin.setValue(state.anime_scale)

        self.anime_density_label = QLabel()
        self.anime_density_label.setObjectName("MutedLabel")
        self.anime_density_spin = QSpinBox()
        self.anime_density_spin.setRange(40, 200)
        self.anime_density_spin.setSingleStep(10)
        self.anime_density_spin.setValue(state.anime_density)

        self.anime_speed_label = QLabel()
        self.anime_speed_label.setObjectName("MutedLabel")
        self.anime_speed_spin = QSpinBox()
        self.anime_speed_spin.setRange(30, 250)
        self.anime_speed_spin.setSingleStep(10)
        self.anime_speed_spin.setValue(state.anime_speed)

        anime_grid.addWidget(self.anime_pack_label, 0, 0)
        anime_grid.addWidget(self.anime_pack_combo, 1, 0)
        anime_grid.addWidget(self.anime_scale_label, 0, 1)
        anime_grid.addWidget(self.anime_scale_spin, 1, 1)
        anime_grid.addWidget(self.anime_density_label, 0, 2)
        anime_grid.addWidget(self.anime_density_spin, 1, 2)
        anime_grid.addWidget(self.anime_speed_label, 0, 3)
        anime_grid.addWidget(self.anime_speed_spin, 1, 3)
        gen_layout.addLayout(anime_grid)

        # Per-language fonts section
        fonts_header = QHBoxLayout()
        self.fonts_title = QLabel()
        self.fonts_title.setObjectName("SectionLabel")
        self.reset_fonts_btn = QPushButton()
        self.reset_fonts_btn.clicked.connect(self._restore_default_fonts)
        fonts_header.addWidget(self.fonts_title, 1)
        fonts_header.addWidget(self.reset_fonts_btn)
        gen_layout.addLayout(fonts_header)

        fonts_grid = QGridLayout()
        fonts_grid.setContentsMargins(0, 0, 0, 0)
        fonts_grid.setHorizontalSpacing(8)
        fonts_grid.setVerticalSpacing(4)
        self.font_labels: dict[str, QLabel] = {}
        self.font_combos: dict[str, QComboBox] = {}
        for col, lang_key in enumerate(VALID_LANGUAGES):
            lbl = QLabel()
            lbl.setObjectName("MutedLabel")
            combo = QComboBox()
            combo.setMaxVisibleItems(12)
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            combo.setMinimumContentsLength(14)
            combo.view().setUniformItemSizes(True)
            families = available_fonts_for_language(lang_key)
            chosen = resolved_font_family(lang_key, self._fonts)
            if chosen not in families:
                families = [chosen] + families
            for idx, family in enumerate(families):
                combo.addItem(family, family)
                combo.setItemData(idx, QFont(family, 10), Qt.ItemDataRole.FontRole)
            active_idx = combo.findData(chosen)
            if active_idx >= 0:
                combo.setCurrentIndex(active_idx)
            combo.currentIndexChanged.connect(
                lambda _idx, lk=lang_key: self._on_font_changed(lk)
            )
            self.font_labels[lang_key] = lbl
            self.font_combos[lang_key] = combo
            fonts_grid.addWidget(lbl, 0, col)
            fonts_grid.addWidget(combo, 1, col)
        gen_layout.addLayout(fonts_grid)

        # Backup import / export
        backup_row = QHBoxLayout()
        self.backup_title = QLabel()
        self.backup_title.setObjectName("SectionLabel")
        self.export_btn = QPushButton()
        self.export_btn.clicked.connect(self._export_progress)
        self.import_btn = QPushButton()
        self.import_btn.clicked.connect(self._import_progress)
        backup_row.addWidget(self.backup_title, 1)
        backup_row.addWidget(self.export_btn)
        backup_row.addWidget(self.import_btn)
        gen_layout.addLayout(backup_row)
        gen_layout.addStretch(1)

        # --- Tab 2: 500 Thresholds ---
        thresh_tab = QWidget()
        thresh_layout = QVBoxLayout(thresh_tab)
        thresh_layout.setContentsMargins(10, 12, 10, 10)
        thresh_layout.setSpacing(10)

        self.thresh_title = QLabel()
        self.thresh_title.setObjectName("SectionLabel")
        thresh_layout.addWidget(self.thresh_title)

        step_row = QHBoxLayout()
        self.step_label = QLabel()
        self.step_label.setObjectName("MutedLabel")
        self.uniform_step_spin = QSpinBox()
        self.uniform_step_spin.setRange(1, 100_000)
        self.uniform_step_spin.setValue(10)
        self.uniform_step_spin.setFixedWidth(90)
        self.apply_step_btn = QPushButton()
        self.apply_step_btn.clicked.connect(self._apply_uniform_step)
        step_row.addWidget(self.step_label)
        step_row.addWidget(self.uniform_step_spin)
        step_row.addWidget(self.apply_step_btn)
        step_row.addStretch(1)
        thresh_layout.addLayout(step_row)

        self.table = QTableWidget(len(DEFAULT_STAGES), 4, self)
        self.table.setObjectName("ThreshTable")
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(False)
        self.table.verticalHeader().setDefaultSectionSize(26)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(0, 42)
        self.table.setColumnWidth(2, 120)
        self.table.setColumnWidth(3, 95)
        self.table.setItemDelegateForColumn(3, ThresholdSpinDelegate(self.table))

        self._populate_table()
        self.table.itemChanged.connect(self._on_table_item_changed)
        thresh_layout.addWidget(self.table, 1)

        reset_row = QHBoxLayout()
        self.reset_thresh_btn = QPushButton()
        self.reset_thresh_btn.clicked.connect(self._restore_default_thresholds)

        self.reset_stats_btn = QPushButton()
        self.reset_stats_btn.setObjectName("DangerButton")
        self.reset_stats_btn.clicked.connect(self._confirm_reset_stats)

        reset_row.addWidget(self.reset_thresh_btn)
        reset_row.addWidget(self.reset_stats_btn)
        thresh_layout.addLayout(reset_row)

        self.tabs.addTab(general_tab, "")
        self.tabs.addTab(thresh_tab, "")
        layout.addWidget(self.tabs, 1)

        actions = QHBoxLayout()
        actions.addStretch(1)

        self.cancel_btn = QPushButton()
        self.cancel_btn.clicked.connect(self.reject)

        self.save_btn = QPushButton()
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.clicked.connect(self.accept)

        actions.addWidget(self.cancel_btn)
        actions.addWidget(self.save_btn)
        layout.addLayout(actions)

        self._apply_language()
        self._apply_palette(palette)

    def _populate_table(self) -> None:
        self._updating_table = True
        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        for idx, stage in enumerate(DEFAULT_STAGES):
            num_item = QTableWidgetItem(str(idx + 1))
            num_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            num_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            name_item = QTableWidgetItem(
                build_color_dot_icon(stage.palette.accent),
                stage.localized_name(self._lang),
            )
            name_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            name_item.setToolTip(stage.localized_description(self._lang))

            effect_item = QTableWidgetItem(stage.localized_effect(self._lang))
            effect_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)

            if idx == 0:
                thresh_item = QTableWidgetItem(tr(self._lang, "base_zero"))
                thresh_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            else:
                thresh_item = QTableWidgetItem()
                thresh_item.setData(Qt.ItemDataRole.EditRole, self._thresholds[idx])
                thresh_item.setFlags(
                    Qt.ItemFlag.ItemIsEnabled
                    | Qt.ItemFlag.ItemIsSelectable
                    | Qt.ItemFlag.ItemIsEditable
                )
            thresh_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            self.table.setItem(idx, 0, num_item)
            self.table.setItem(idx, 1, name_item)
            self.table.setItem(idx, 2, effect_item)
            self.table.setItem(idx, 3, thresh_item)
        self.table.blockSignals(False)
        self.table.setUpdatesEnabled(True)
        self._updating_table = False

    def _on_tab_changed(self, tab_idx: int) -> None:
        if tab_idx == 1 and self._table_labels_dirty:
            self._table_labels_dirty = False
            self._refresh_table_values_and_labels()

    def _refresh_table_values_and_labels(self) -> None:
        self._updating_table = True
        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        for idx, stage in enumerate(DEFAULT_STAGES):
            name_item = self.table.item(idx, 1)
            if name_item is not None:
                name_item.setText(stage.localized_name(self._lang))
                name_item.setToolTip(stage.localized_description(self._lang))

            effect_item = self.table.item(idx, 2)
            if effect_item is not None:
                effect_item.setText(stage.localized_effect(self._lang))

            thresh_item = self.table.item(idx, 3)
            if thresh_item is not None:
                if idx == 0:
                    thresh_item.setText(tr(self._lang, "base_zero"))
                else:
                    thresh_item.setData(Qt.ItemDataRole.EditRole, self._thresholds[idx])
        self.table.blockSignals(False)
        self.table.setUpdatesEnabled(True)
        self._updating_table = False

    def _on_table_item_changed(self, item: QTableWidgetItem) -> None:
        if self._updating_table or item.column() != 3 or item.row() == 0:
            return
        raw = item.data(Qt.ItemDataRole.EditRole)
        val = int(raw) if isinstance(raw, (int, float)) else self._thresholds[item.row()]
        self._thresholds[item.row()] = val
        self._thresholds = normalize_thresholds(self._thresholds)
        self._refresh_table_values_and_labels()

    def _apply_font_preview(self) -> None:
        family = resolved_font_family(self._lang, self._fonts)
        base_font = QFont(family, 9)
        bold_font = QFont(family, 9, QFont.Weight.DemiBold)
        self.general_tab.setFont(base_font)
        for child in self.general_tab.findChildren(QLabel):
            child.setFont(bold_font if child.objectName() == "SectionLabel" else base_font)
        for btn in self.general_tab.findChildren(QPushButton):
            btn.setFont(base_font)
        for cb in self.general_tab.findChildren(QCheckBox):
            cb.setFont(base_font)
        self.save_btn.setFont(bold_font)
        self.cancel_btn.setFont(base_font)

    def _on_font_changed(self, lang_key: LanguageCode) -> None:
        if self._updating_fonts:
            return
        combo = self.font_combos[lang_key]
        family = combo.currentData()
        if isinstance(family, str) and family.strip():
            self._fonts[lang_key] = family.strip()
        if lang_key == self._lang:
            self._apply_font_preview()

    def _restore_default_fonts(self) -> None:
        self._updating_fonts = True
        self._fonts = dict(DEFAULT_FONTS)
        for lang_key in VALID_LANGUAGES:
            combo = self.font_combos[lang_key]
            idx = combo.findData(DEFAULT_FONTS[lang_key])
            if idx >= 0:
                combo.setCurrentIndex(idx)
        self._updating_fonts = False
        self._apply_font_preview()

    def _on_language_changed(self) -> None:
        self._lang = self.lang_combo.currentData()
        self._apply_language()
        if self.tabs.currentIndex() == 1:
            self._refresh_table_values_and_labels()
        else:
            self._table_labels_dirty = True
        self._apply_font_preview()

    def _apply_language(self) -> None:
        lang = self._lang
        self.setWindowTitle(tr(lang, "settings_title"))
        self.tabs.setTabText(0, tr(lang, "settings_title"))
        self.tabs.setTabText(1, tr(lang, "col_clicks"))
        self.lang_label.setText(tr(lang, "lbl_language"))
        self.source_label.setText(tr(lang, "lbl_source"))
        for idx, key in enumerate(VALID_SOURCES):
            self.source_combo.setItemText(idx, source_label(lang, key))
        self.position_title.setText(tr(lang, "lbl_position_section"))
        self.anchor_label.setText(tr(lang, "lbl_anchor"))
        for idx, key in enumerate(VALID_ANCHORS):
            self.anchor_combo.setItemText(idx, tr(lang, f"anchor_{key}"))
        self.offset_label.setText(tr(lang, "lbl_offset"))
        self.width_label.setText(tr(lang, "lbl_widget_width"))
        self.opacity_label.setText(tr(lang, "lbl_widget_opacity"))
        self.anime_checkbox.setText(tr(lang, "lbl_anime_bg"))
        self.custom_icons_btn.setText(tr(lang, "btn_custom_icons"))
        self.autostart_checkbox.setText(tr(lang, "lbl_autostart"))
        self.game_dnd_checkbox.setText(tr(lang, "lbl_game_dnd"))
        self.anime_section_title.setText(tr(lang, "lbl_anime_section"))
        self.anime_pack_label.setText(tr(lang, "lbl_anime_pack"))
        for idx, pack_key in enumerate(VALID_ANIME_FILTERS):
            self.anime_pack_combo.setItemText(idx, tr(lang, f"pack_{pack_key}"))
        self.anime_scale_label.setText(tr(lang, "lbl_anime_scale"))
        self.anime_density_label.setText(tr(lang, "lbl_anime_density"))
        self.anime_speed_label.setText(tr(lang, "lbl_anime_speed"))
        self.fonts_title.setText(tr(lang, "lbl_fonts_section"))
        self.reset_fonts_btn.setText(tr(lang, "btn_reset_fonts"))
        for lang_key in VALID_LANGUAGES:
            self.font_labels[lang_key].setText(tr(lang, f"lbl_font_{lang_key}"))
        self.backup_title.setText(tr(lang, "lbl_backup_section"))
        self.export_btn.setText(tr(lang, "btn_export_progress"))
        self.import_btn.setText(tr(lang, "btn_import_progress"))
        self.thresh_title.setText(tr(lang, "lbl_thresholds", count=len(DEFAULT_STAGES)))
        self.step_label.setText(tr(lang, "lbl_quick_step"))
        self.apply_step_btn.setText(tr(lang, "btn_apply_all"))
        self.table.setHorizontalHeaderLabels(
            [
                tr(lang, "col_num"),
                tr(lang, "col_theme"),
                tr(lang, "col_effect"),
                tr(lang, "col_clicks"),
            ]
        )
        self.reset_thresh_btn.setText(tr(lang, "btn_defaults"))
        self.reset_stats_btn.setText(tr(lang, "btn_reset_all"))
        self.cancel_btn.setText(tr(lang, "btn_cancel"))
        self.save_btn.setText(tr(lang, "btn_save"))

    def _export_progress(self) -> None:
        dest, _ = QFileDialog.getSaveFileName(
            self,
            tr(self._lang, "btn_export_progress"),
            "click_tracker_backup.json",
            "JSON (*.json)",
        )
        if not dest:
            return
        try:
            StateStore.export_to_file(Path(dest), self._state)
            QMessageBox.information(
                self,
                tr(self._lang, "btn_export_progress"),
                tr(self._lang, "export_success", path=dest),
            )
        except OSError as exc:
            QMessageBox.warning(
                self,
                tr(self._lang, "btn_export_progress"),
                tr(self._lang, "import_error", msg=str(exc)),
            )

    def _import_progress(self) -> None:
        src, _ = QFileDialog.getOpenFileName(
            self,
            tr(self._lang, "btn_import_progress"),
            "",
            "JSON (*.json)",
        )
        if not src:
            return
        try:
            imported = StateStore.import_from_file(Path(src))
        except (OSError, ValueError, TypeError) as exc:
            QMessageBox.warning(
                self,
                tr(self._lang, "btn_import_progress"),
                tr(self._lang, "import_error", msg=str(exc)),
            )
            return
        if self._on_state_imported is not None:
            self._on_state_imported(imported)
        QMessageBox.information(
            self,
            tr(self._lang, "btn_import_progress"),
            tr(self._lang, "import_success"),
        )
        self.reject()

    def _restore_default_thresholds(self) -> None:
        self._thresholds = default_thresholds()
        self._refresh_table_values_and_labels()

    def _apply_uniform_step(self) -> None:
        self._thresholds = build_uniform_thresholds(self.uniform_step_spin.value())
        self._refresh_table_values_and_labels()

    def _confirm_reset_stats(self) -> None:
        answer = QMessageBox.question(
            self,
            tr(self._lang, "confirm_reset_title"),
            tr(self._lang, "confirm_reset_body"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._on_reset_all()

    def result_thresholds(self) -> list[int]:
        return normalize_thresholds(self._thresholds)

    def result_source(self) -> StageSource:
        return self.source_combo.currentData()

    def result_taskbar_offset(self) -> int:
        return self.offset_spin.value()

    def result_language(self) -> LanguageCode:
        return self.lang_combo.currentData()

    def result_show_anime(self) -> bool:
        return self.anime_checkbox.isChecked()

    def result_autostart(self) -> bool:
        return self.autostart_checkbox.isChecked()

    def result_fonts(self) -> dict[str, str]:
        return dict(self._fonts)

    def result_anchor(self) -> TaskbarAnchor:
        return self.anchor_combo.currentData()

    def result_widget_width(self) -> int:
        return self.width_spin.value()

    def result_widget_opacity(self) -> int:
        return self.opacity_spin.value()

    def result_game_dnd(self) -> bool:
        return self.game_dnd_checkbox.isChecked()

    def result_anime_pack(self) -> str:
        return str(self.anime_pack_combo.currentData() or "all")

    def result_anime_scale(self) -> int:
        return self.anime_scale_spin.value()

    def result_anime_density(self) -> int:
        return self.anime_density_spin.value()

    def result_anime_speed(self) -> int:
        return self.anime_speed_spin.value()

    def _apply_palette(self, p: ThemePalette) -> None:
        self._apply_font_preview()
        if self._base_styled:
            return
        self._base_styled = True
        font_css = ui_font_css(self._lang, self._fonts)
        self.setStyleSheet(
            f"""
            QDialog {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p.window_bg}, stop:1 {p.window_bg_alt});
                color: {p.text_primary};
                font-family: {font_css};
            }}
            QTabWidget::pane {{
                border: 1px solid {p.card_border};
                border-radius: 10px;
                background-color: {p.window_bg};
            }}
            QTabBar::tab {{
                background-color: {p.button_bg};
                color: {p.text_secondary};
                border: 1px solid {p.button_border};
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 6px 14px;
                margin-right: 4px;
                font-weight: 600;
            }}
            QTabBar::tab:selected {{
                background-color: {p.card_bg};
                color: {p.text_primary};
            }}
            QLabel {{
                color: {p.text_primary};
                font-family: {font_css};
                font-size: 13px;
            }}
            QLabel#SectionLabel {{
                font-weight: 600;
                font-size: 13px;
            }}
            QLabel#MutedLabel {{
                color: {p.text_secondary};
                font-size: 12px;
            }}
            QTableWidget#ThreshTable {{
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
            QComboBox, QSpinBox {{
                background-color: {p.card_bg};
                color: {p.text_primary};
                border: 1px solid {p.button_border};
                border-radius: 7px;
                padding: 5px 8px;
                font-size: 13px;
            }}
            QCheckBox {{
                color: {p.text_primary};
                font-size: 13px;
                spacing: 8px;
            }}
            QPushButton {{
                background-color: {p.button_bg};
                color: {p.text_primary};
                border: 1px solid {p.button_border};
                border-radius: 8px;
                padding: 7px 14px;
                font-size: 13px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {p.button_hover};
            }}
            QPushButton#PrimaryButton {{
                background-color: {p.accent};
                color: {p.accent_text};
                border: 1px solid {p.accent};
                font-weight: 600;
            }}
            QPushButton#PrimaryButton:hover {{
                background-color: {p.accent_hover};
            }}
            QPushButton#DangerButton {{
                color: #DC2626;
            }}
            """
        )


class DetailsWindow(QWidget):
    """Expandable statistics and configuration panel linked to the taskbar widget."""

    source_selected = Signal(str)
    pause_toggled = Signal()
    reset_session_requested = Signal()
    settings_requested = Signal()
    achievements_requested = Signal()
    themes_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setMinimumSize(520, 625)
        self.resize(545, 650)
        self._is_dark = False
        self._lang = "ru"
        self._fonts: dict[str, str] = dict(DEFAULT_FONTS)
        self._history_days = 7
        self._history_series: list[tuple[str, int]] = []
        self._daily_history: dict[str, int] = {}
        self._app_clicks: dict[str, int] = {}
        self._today_date = ""
        self._last_palette: ThemePalette | None = None
        self._last_titlebar_dark: bool | None = None
        self._last_style_key: tuple | None = None
        self._last_dot_key: tuple | None = None
        self._last_effect_key: tuple | None = None
        self._last_dot_sync_key: tuple | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setObjectName("DetailsRoot")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        header = QHBoxLayout()
        self.theme_badge = QLabel()
        self.theme_badge.setObjectName("ThemeBadge")
        self.status_badge = QLabel()
        self.status_badge.setObjectName("StatusBadge")
        header.addWidget(self.theme_badge)
        header.addStretch(1)
        header.addWidget(self.status_badge)
        layout.addLayout(header)

        self.hero_card = EffectCard(corner_radius=12)
        self.hero_card.setObjectName("HeroCard")
        hero_layout = QVBoxLayout(self.hero_card)
        hero_layout.setContentsMargins(18, 16, 18, 14)
        hero_layout.setSpacing(6)

        self.hero_caption = QLabel()
        self.hero_caption.setObjectName("MutedLabel")
        self.hero_caption.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.counter_label = QLabel("0")
        self.counter_label.setObjectName("HeroCounter")
        self.counter_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.counter_label.setFont(QFont("Segoe UI", 34, QFont.Weight.Bold))
        self.counter_label.setMinimumHeight(46)

        self.theme_desc_label = QLabel()
        self.theme_desc_label.setObjectName("MutedLabel")
        self.theme_desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.theme_desc_label.setWordWrap(True)

        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(7)

        self.next_stage_label = QLabel()
        self.next_stage_label.setObjectName("ProgressCaption")
        self.next_stage_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        dots_row = QHBoxLayout()
        dots_row.setSpacing(6)
        dots_row.addStretch(1)
        self.stage_dots: list[QLabel] = []
        for _ in range(10):
            dot = QLabel()
            dot.setFixedSize(24, 6)
            self.stage_dots.append(dot)
            dots_row.addWidget(dot)
        dots_row.addStretch(1)

        hero_layout.addWidget(self.hero_caption)
        hero_layout.addWidget(self.counter_label)
        hero_layout.addWidget(self.theme_desc_label)
        hero_layout.addSpacing(2)
        hero_layout.addWidget(self.progress_bar)
        hero_layout.addWidget(self.next_stage_label)
        hero_layout.addSpacing(2)
        hero_layout.addLayout(dots_row)
        layout.addWidget(self.hero_card)

        self.combo_card = QFrame()
        self.combo_card.setObjectName("Card")
        combo_layout = QVBoxLayout(self.combo_card)
        combo_layout.setContentsMargins(12, 7, 12, 7)
        combo_layout.setSpacing(4)
        combo_top = QHBoxLayout()
        self.combo_title_label = QLabel()
        self.combo_title_label.setObjectName("MutedLabel")
        self.combo_status_label = QLabel()
        self.combo_status_label.setObjectName("ComboStatus")
        self.combo_status_label.setProperty("fever", False)
        combo_top.addWidget(self.combo_title_label)
        combo_top.addStretch(1)
        combo_top.addWidget(self.combo_status_label)
        self.combo_bar = QProgressBar()
        self.combo_bar.setObjectName("ComboBar")
        self.combo_bar.setProperty("fever", False)
        self.combo_bar.setTextVisible(False)
        self.combo_bar.setRange(0, 100)
        self.combo_bar.setValue(0)
        self.combo_bar.setFixedHeight(6)
        combo_layout.addLayout(combo_top)
        combo_layout.addWidget(self.combo_bar)
        layout.addWidget(self.combo_card)

        stats_row = QHBoxLayout()
        stats_row.setSpacing(8)
        self.session_card = StatCard("")
        self.session_card.clicked.connect(lambda: self.source_selected.emit("session"))
        self.today_card = StatCard("")
        self.today_card.clicked.connect(lambda: self.source_selected.emit("today"))
        self.total_card = StatCard("")
        self.total_card.clicked.connect(lambda: self.source_selected.emit("total"))
        stats_row.addWidget(self.session_card)
        stats_row.addWidget(self.today_card)
        stats_row.addWidget(self.total_card)
        layout.addLayout(stats_row)

        details_card = QFrame()
        details_card.setObjectName("Card")
        details_layout = QHBoxLayout(details_card)
        details_layout.setContentsMargins(14, 10, 14, 10)
        self.buttons_label = QLabel()
        self.buttons_label.setObjectName("DetailsLabel")
        self.rate_label = QLabel()
        self.rate_label.setObjectName("RateLabel")
        details_layout.addWidget(self.buttons_label)
        details_layout.addStretch(1)
        details_layout.addWidget(self.rate_label)
        layout.addWidget(details_card)

        analytics_row = QHBoxLayout()
        analytics_row.setSpacing(8)

        self.history_card = QFrame()
        self.history_card.setObjectName("Card")
        hist_layout = QVBoxLayout(self.history_card)
        hist_layout.setContentsMargins(12, 8, 12, 8)
        hist_layout.setSpacing(5)
        hist_top = QHBoxLayout()
        hist_top.setSpacing(6)
        self.history_title_label = QLabel()
        self.history_title_label.setObjectName("CardTitleLabel")
        self.history_stats_label = QLabel()
        self.history_stats_label.setObjectName("MutedLabel")
        self.history_range_btn = QPushButton()
        self.history_range_btn.setObjectName("RangeBtn")
        self.history_range_btn.setFixedWidth(48)
        self.history_range_btn.clicked.connect(self._toggle_history_range)
        hist_top.addWidget(self.history_title_label, 1)
        hist_top.addWidget(self.history_range_btn)
        self.history_chart = DailyActivityChart()
        self.history_chart.setFixedHeight(44)
        hist_layout.addLayout(hist_top)
        hist_layout.addWidget(self.history_chart, 1)
        hist_layout.addWidget(self.history_stats_label)

        self.apps_card = QFrame()
        self.apps_card.setObjectName("Card")
        apps_layout = QVBoxLayout(self.apps_card)
        apps_layout.setContentsMargins(12, 8, 12, 8)
        apps_layout.setSpacing(4)
        self.apps_title_label = QLabel()
        self.apps_title_label.setObjectName("CardTitleLabel")
        apps_layout.addWidget(self.apps_title_label)

        self.apps_empty_label = QLabel()
        self.apps_empty_label.setObjectName("MutedLabel")
        self.apps_empty_label.setWordWrap(True)
        apps_layout.addWidget(self.apps_empty_label)

        self.app_rows: list[tuple[QWidget, QLabel, QProgressBar, QLabel]] = []
        for _ in range(5):
            row_w = QWidget()
            row_l = QHBoxLayout(row_w)
            row_l.setContentsMargins(0, 0, 0, 0)
            row_l.setSpacing(6)
            name_lbl = QLabel()
            name_lbl.setObjectName("AppNameLabel")
            name_lbl.setFixedWidth(84)
            bar = QProgressBar()
            bar.setObjectName("AppBar")
            bar.setTextVisible(False)
            bar.setFixedHeight(4)
            cnt_lbl = QLabel()
            cnt_lbl.setObjectName("AppCountLabel")
            cnt_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            cnt_lbl.setMinimumWidth(46)
            row_l.addWidget(name_lbl)
            row_l.addWidget(bar, 1)
            row_l.addWidget(cnt_lbl)
            row_w.setVisible(False)
            self.app_rows.append((row_w, name_lbl, bar, cnt_lbl))
            apps_layout.addWidget(row_w)
        apps_layout.addStretch(1)

        analytics_row.addWidget(self.history_card, 1)
        analytics_row.addWidget(self.apps_card, 1)
        layout.addLayout(analytics_row)

        controls = QHBoxLayout()
        controls.setSpacing(8)
        self.pause_btn = QPushButton()
        self.pause_btn.setObjectName("PrimaryButton")
        self.pause_btn.clicked.connect(self.pause_toggled.emit)

        self.reset_session_btn = QPushButton()
        self.reset_session_btn.clicked.connect(self.reset_session_requested.emit)

        self.settings_btn = QPushButton()
        self.settings_btn.clicked.connect(self.settings_requested.emit)

        controls.addWidget(self.pause_btn, 2)
        controls.addWidget(self.reset_session_btn, 2)
        controls.addWidget(self.settings_btn, 2)
        layout.addLayout(controls)

        extra_controls = QHBoxLayout()
        extra_controls.setSpacing(8)
        self.achievements_btn = QPushButton()
        self.achievements_btn.clicked.connect(self.achievements_requested.emit)
        self.themes_btn = QPushButton()
        self.themes_btn.clicked.connect(self.themes_requested.emit)
        extra_controls.addWidget(self.achievements_btn, 1)
        extra_controls.addWidget(self.themes_btn, 1)
        layout.addLayout(extra_controls)

    def sync_content(
        self,
        *,
        state: AppState,
        session_clicks: int,
        active_clicks: int,
        stage_idx: int,
        stage: ThemeStage,
        next_threshold: int | None,
        thresholds: list[int],
        cpm: int,
        paused: bool,
        dnd_active: bool = False,
        combo: ComboSnapshot | None = None,
    ) -> None:
        lang = state.language
        self._lang = lang
        self._fonts = normalize_fonts(state.fonts)
        self._is_dark = stage.is_dark
        self.setWindowTitle(tr(lang, "details_title"))

        self.hero_caption.setText(tr(lang, f"hero_{state.stage_source}"))
        self.counter_label.setFont(
            QFont(resolved_font_family(lang, self._fonts), 36, QFont.Weight.Bold)
        )
        self.counter_label.setText(format_count(active_clicks))
        self.theme_badge.setText(
            tr(
                lang,
                "theme_badge",
                idx=stage_idx + 1,
                total=len(DEFAULT_STAGES),
                name=stage.localized_name(lang),
            )
        )
        self.theme_desc_label.setText(
            tr(
                lang,
                "effect_caption",
                desc=stage.localized_description(lang),
                effect=stage.localized_effect(lang),
                border=stage.localized_border(lang),
            )
        )
        self.hero_card.effect_canvas.set_paused(paused)
        if dnd_active:
            self.status_badge.setText(tr(lang, "status_game_dnd"))
        else:
            self.status_badge.setText(
                tr(lang, "status_paused" if paused else "status_tracking")
            )
        self.pause_btn.setText(tr(lang, "btn_resume" if paused else "btn_pause"))
        self.reset_session_btn.setText(tr(lang, "btn_reset_session"))
        self.settings_btn.setText(tr(lang, "btn_settings"))
        unlocked_ach = sum(1 for a in ACHIEVEMENTS if a.id in state.unlocked_achievements)
        self.achievements_btn.setText(
            f"🏆 {tr(lang, 'btn_achievements')} ({unlocked_ach}/{len(ACHIEVEMENTS)})"
        )
        self.themes_btn.setText(f"🎨 {tr(lang, 'btn_themes')} ({len(DEFAULT_STAGES)})")
        self.update_combo(combo)

        current_floor = thresholds[stage_idx]
        if next_threshold is None:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100)
            self.next_stage_label.setText(
                tr(lang, "max_theme_details", floor=format_count(current_floor))
            )
        else:
            span = max(1, next_threshold - current_floor)
            progressed = max(0, active_clicks - current_floor)
            remaining = max(0, next_threshold - active_clicks)
            next_name = DEFAULT_STAGES[stage_idx + 1].localized_name(lang)
            self.progress_bar.setRange(0, span)
            self.progress_bar.setValue(min(span, progressed))
            self.next_stage_label.setText(
                tr(
                    lang,
                    "next_theme_details",
                    name=next_name,
                    remaining=format_count(remaining),
                    current=format_count(active_clicks),
                    target=format_count(next_threshold),
                )
            )

        self.session_card.set_title(tr(lang, "card_session"))
        self.today_card.set_title(tr(lang, "card_today"))
        self.total_card.set_title(tr(lang, "card_total"))
        self.session_card.set_value(session_clicks)
        self.today_card.set_value(state.today_clicks)
        self.total_card.set_value(state.total_clicks)
        self.session_card.set_active(state.stage_source == "session")
        self.today_card.set_active(state.stage_source == "today")
        self.total_card.set_active(state.stage_source == "total")

        btns = state.buttons
        parts = [
            f"{tr(lang, 'lmb')}: {format_count(btns.left)}",
            f"{tr(lang, 'rmb')}: {format_count(btns.right)}",
            f"{tr(lang, 'mmb')}: {format_count(btns.middle)}",
        ]
        if btns.other > 0:
            parts.append(f"{tr(lang, 'other_btn')}: {format_count(btns.other)}")
        self.buttons_label.setText("  •  ".join(parts))
        self.rate_label.setText(tr(lang, "cpm_unit", cpm=format_count(cpm)))

        self._daily_history = state.daily_history
        self._app_clicks = state.app_clicks
        self._today_date = state.today_date
        self._refresh_history_card()
        self._refresh_apps_card()

        dot_sync_key = (
            lang,
            stage_idx,
            thresholds[0],
            thresholds[-1],
            thresholds[stage_idx],
        )
        if dot_sync_key != self._last_dot_sync_key:
            self._last_dot_sync_key = dot_sync_key
            group_size = max(1, len(DEFAULT_STAGES) // len(self.stage_dots))
            current_group = min(len(self.stage_dots) - 1, stage_idx // group_size)
            for g_idx, dot in enumerate(self.stage_dots):
                start_idx = g_idx * group_size
                end_idx = min(len(DEFAULT_STAGES) - 1, start_idx + group_size - 1)
                dot.setToolTip(
                    tr(
                        lang,
                        "group_tooltip",
                        start=start_idx + 1,
                        end=end_idx + 1,
                        min_t=format_count(thresholds[start_idx]),
                        max_t=format_count(thresholds[end_idx]),
                    )
                )
                dot.setProperty("reached", g_idx <= current_group)
                dot.setProperty("current", g_idx == current_group)

    def _toggle_history_range(self) -> None:
        self._history_days = 30 if self._history_days == 7 else 7
        self._refresh_history_card()

    def _refresh_history_card(self) -> None:
        lang = self._lang
        self.history_title_label.setText(tr(lang, "history_title"))
        self.history_range_btn.setText(
            tr(lang, "history_7d" if self._history_days == 7 else "history_30d")
        )
        streak = compute_streak(self._daily_history, today_str=self._today_date)
        avg = average_daily_clicks(
            self._daily_history,
            today_str=self._today_date,
            days=self._history_days,
        )
        self.history_stats_label.setText(
            tr(lang, "history_stats", streak=streak, avg=format_count(avg))
        )
        self._history_series = recent_daily_series(
            self._daily_history,
            today_str=self._today_date,
            days=self._history_days,
        )
        if self._last_palette is not None:
            self.history_chart.set_data(self._history_series, self._last_palette)

    def _refresh_apps_card(self) -> None:
        lang = self._lang
        self.apps_title_label.setText(tr(lang, "apps_title"))
        self.apps_empty_label.setText(tr(lang, "apps_empty"))
        ranked = top_apps(self._app_clicks, limit=5)
        self.apps_empty_label.setVisible(len(ranked) == 0)
        max_cnt = max((cnt for _name, cnt in ranked), default=1)
        for idx, (row_w, name_lbl, bar, cnt_lbl) in enumerate(self.app_rows):
            if idx < len(ranked):
                name, cnt = ranked[idx]
                fm = name_lbl.fontMetrics()
                elided = fm.elidedText(name, Qt.TextElideMode.ElideRight, name_lbl.width())
                name_lbl.setText(elided)
                name_lbl.setToolTip(f"{name}: {format_count(cnt)}")
                bar.setRange(0, max(1, max_cnt))
                bar.setValue(cnt)
                cnt_lbl.setText(format_count(cnt))
                row_w.setVisible(True)
            else:
                row_w.setVisible(False)

    def update_combo(self, combo: ComboSnapshot | None) -> None:
        """Update the heat / combo meter and Fever highlight without reparsing CSS."""
        snap = combo or ComboSnapshot(heat=0.0, multiplier=1, streak=0, fever=False)
        lang = self._lang
        self.combo_title_label.setText(tr(lang, "combo_label"))
        self.combo_bar.setValue(int(round(snap.heat * 100.0)))
        if snap.fever:
            text = tr(lang, "combo_fever", mult=snap.multiplier, streak=snap.streak)
        elif snap.multiplier >= 2 or snap.streak >= 2:
            text = tr(lang, "combo_active", mult=snap.multiplier, streak=snap.streak)
        else:
            text = tr(lang, "combo_idle")
        self.combo_status_label.setText(text)
        if bool(self.combo_bar.property("fever")) != snap.fever:
            self.combo_bar.setProperty("fever", snap.fever)
            self.combo_bar.style().unpolish(self.combo_bar)
            self.combo_bar.style().polish(self.combo_bar)
        if bool(self.combo_status_label.property("fever")) != snap.fever:
            self.combo_status_label.setProperty("fever", snap.fever)
            self.combo_status_label.style().unpolish(self.combo_status_label)
            self.combo_status_label.style().polish(self.combo_status_label)

    def trigger_click_pulse(self) -> None:
        self.hero_card.effect_canvas.trigger_click_pulse()

    def apply_palette(
        self,
        p: ThemePalette,
        is_dark: bool,
        effect_id: str = "ripples",
        border_id: str = "solid_clean",
        stage_progress: float = 0.0,
    ) -> None:
        self._is_dark = is_dark
        self._last_palette = p
        self.history_chart.set_data(self._history_series, p)
        if self.isVisible() and self._last_titlebar_dark != is_dark:
            apply_windows_titlebar_theme(int(self.winId()), is_dark)
            self._last_titlebar_dark = is_dark

        effect_key = (
            effect_id,
            p.accent,
            p.badge_text,
            p.card_border,
            p.card_bg,
            is_dark,
            border_id,
            round(float(stage_progress), 3),
        )
        if effect_key != self._last_effect_key:
            self._last_effect_key = effect_key
            self.hero_card.effect_canvas.set_effect(
                effect_id, p, is_dark, border_id, stage_progress
            )

        dot_states = tuple(
            (bool(dot.property("current")), bool(dot.property("reached")))
            for dot in self.stage_dots
        )
        dot_key = (dot_states, p.accent, p.badge_text, p.progress_bg)
        if dot_key != self._last_dot_key:
            self._last_dot_key = dot_key
            for dot in self.stage_dots:
                if bool(dot.property("current")):
                    dot.setStyleSheet(f"background-color: {p.accent}; border-radius: 3px;")
                elif bool(dot.property("reached")):
                    dot.setStyleSheet(f"background-color: {p.badge_text}; border-radius: 3px;")
                else:
                    dot.setStyleSheet(f"background-color: {p.progress_bg}; border-radius: 3px;")

        font_css = ui_font_css(self._lang, self._fonts)
        style_key = (p, font_css)
        if style_key == self._last_style_key:
            return
        self._last_style_key = style_key
        self.setStyleSheet(
            f"""
            QWidget#DetailsRoot {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p.window_bg}, stop:1 {p.window_bg_alt});
                color: {p.text_primary};
                font-family: {font_css};
            }}
            QWidget#DetailsRoot QLabel, QWidget#DetailsRoot QPushButton {{
                font-family: {font_css};
            }}
            QLabel#CardTitleLabel {{
                color: {p.text_secondary};
                font-size: 11px;
                font-weight: 700;
            }}
            QLabel#AppNameLabel {{
                color: {p.text_primary};
                font-size: 11px;
                font-weight: 600;
            }}
            QLabel#AppCountLabel {{
                color: {p.text_secondary};
                font-size: 11px;
            }}
            QPushButton#RangeBtn {{
                padding: 4px 8px;
                border-radius: 7px;
                font-size: 11px;
                font-weight: 700;
            }}
            QFrame#HeroCard {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p.card_bg}, stop:1 {p.card_bg_alt});
                border: none;
                border-radius: 12px;
            }}
            QFrame#Card, QFrame#StatCard {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p.card_bg}, stop:1 {p.card_bg_alt});
                border: 1px solid {p.card_border};
                border-radius: 12px;
            }}
            QFrame#StatCard[active="true"] {{
                border: 2px solid {p.accent};
            }}
            QLabel {{
                color: {p.text_primary};
            }}
            QLabel#MutedLabel, QLabel#ProgressCaption, QLabel#StatTitle {{
                color: {p.text_secondary};
                font-size: 12px;
            }}
            QLabel#StatValue {{
                color: {p.text_primary};
                font-size: 17px;
                font-weight: 700;
            }}
            QLabel#DetailsLabel {{
                color: {p.text_secondary};
                font-size: 12px;
            }}
            QLabel#RateLabel {{
                color: {p.accent};
                font-size: 12px;
                font-weight: 700;
            }}
            QLabel#ThemeBadge {{
                background-color: {p.badge_bg};
                color: {p.badge_text};
                border-radius: 999px;
                padding: 4px 10px;
                font-size: 12px;
                font-weight: 600;
            }}
            QLabel#StatusBadge {{
                color: {p.text_secondary};
                font-size: 12px;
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
            QLabel#ComboStatus {{
                color: {p.accent};
                font-size: 11px;
                font-weight: 700;
            }}
            QLabel#ComboStatus[fever="true"] {{
                color: #F97316;
            }}
            QProgressBar#ComboBar::chunk[fever="true"] {{
                background-color: #F97316;
                border-radius: 3px;
            }}
            QPushButton {{
                background-color: {p.button_bg};
                color: {p.text_primary};
                border: 1px solid {p.button_border};
                border-radius: 9px;
                padding: 7px 10px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {p.button_hover};
            }}
            QPushButton#PrimaryButton {{
                background-color: {p.accent};
                color: {p.accent_text};
                border: 1px solid {p.accent};
            }}
            QPushButton#PrimaryButton:hover {{
                background-color: {p.accent_hover};
            }}
            """
        )

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        apply_windows_titlebar_theme(int(self.winId()), self._is_dark)

    def closeEvent(self, event: QCloseEvent) -> None:
        event.ignore()
        self.hide()


class ClickWidgetWindow(QWidget):
    """Non-movable compact widget locked onto the Windows taskbar."""

    def __init__(
        self,
        store: StateStore,
        monitor: GlobalClickMonitor,
        sprites_dir: Path | None = None,
    ) -> None:
        super().__init__()
        self.store = store
        self.state = self.store.load()
        self.monitor = monitor
        self.rate_tracker = ClickRateTracker(window_seconds=60.0)
        self.combo_tracker = ComboTracker()
        self.session_clicks = 0

        resolved_sprites_dir = (
            sprites_dir
            if sprites_dir is not None
            else Path(__file__).resolve().parent.parent / "assets" / "anime"
        )
        self._sprites_dir = resolved_sprites_dir
        self.sprite_bank = AnimeSpriteBank(resolved_sprites_dir)

        self._dirty = False
        self._fullscreen_dnd_active = False
        self._thresholds = normalize_thresholds(self.state.thresholds)
        self._taskbar_rect = detect_taskbar_rect()
        self._details_dirty = True
        self._tooltips_dirty = True
        self._last_tooltip_ts = 0.0
        self._last_tray_tooltip = ""
        self._last_surface_tooltip = ""
        self._last_dot_color: str | None = None
        self._last_surface_style_key: tuple | None = None
        self._last_surface_effect_key: tuple | None = None
        self._style_dirty = True
        self._anim_bucket = -1
        self._last_tray_icon_ts = 0.0
        self._tray_icon_dirty = False

        self._current_stage_idx = 0
        self._current_palette = DEFAULT_STAGES[0].palette
        self._start_palette = self._current_palette
        self._target_palette = self._current_palette

        self._theme_anim = QVariantAnimation(self)
        self._theme_anim.setDuration(420)
        self._theme_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._theme_anim.valueChanged.connect(self._on_theme_anim_step)

        self._save_timer = QTimer(self)
        self._save_timer.setInterval(2000)
        self._save_timer.timeout.connect(self._flush_if_dirty)
        self._save_timer.start()

        self._rate_timer = QTimer(self)
        self._rate_timer.setInterval(1000)
        self._rate_timer.timeout.connect(self._refresh_rate_and_day)
        self._rate_timer.start()

        self._pin_timer = QTimer(self)
        self._pin_timer.setInterval(250)
        self._pin_timer.timeout.connect(self._enforce_taskbar_pin)
        self._pin_timer.start()

        self._zorder_timer = QTimer(self)
        self._zorder_timer.setSingleShot(True)
        self._zorder_timer.setInterval(20)
        self._zorder_timer.timeout.connect(self._raise_if_visible)

        self._win_event_hook = None
        self._win_event_cb = None

        self._combo_timer = QTimer(self)
        self._combo_timer.setInterval(120)
        self._combo_timer.timeout.connect(self._on_combo_tick)

        self.details_window = DetailsWindow()
        self.details_window.hero_card.effect_canvas.set_sprite_bank(self.sprite_bank)
        self._connect_details_window()

        self._setup_widget_window()
        self._setup_ui()
        self.surface.effect_canvas.set_sprite_bank(self.sprite_bank)
        self._setup_tray()
        self._connect_monitor()

        init_stage_idx, _, _ = resolve_stage(self._active_theme_clicks(), self._thresholds)
        if evaluate_achievements(
            self.state,
            session_clicks=0,
            current_cpm=0,
            stage_idx=init_stage_idx,
        ):
            self._dirty = True

        self.snap_to_taskbar()
        self._sync_ui(animate_theme=False)
        self.monitor.start()

    def _target_widget_size(self) -> tuple[int, int]:
        if self.state.compact_mode:
            digits = len(format_count(self._active_theme_clicks()))
            combo_pad = 48 if self.combo_tracker.snapshot().multiplier >= 2 else 0
            compact_w = max(96, min(self.state.widget_width, 66 + digits * 10 + combo_pad))
            return compact_w, 34
        return self.state.widget_width, 42

    def _apply_compact_geometry(self) -> None:
        compact = self.state.compact_mode
        w, h = self._target_widget_size()
        if self.width() != w or self.height() != h:
            self.setFixedSize(w, h)
        self.theme_label.setVisible(not compact)
        self.next_label.setVisible(not compact)
        self.pause_btn.setVisible(not compact)
        self.expand_btn.setVisible(not compact)
        self.progress_bar.setVisible(not compact)
        self.compact_btn.setText("›" if compact else "‹")
        self.compact_btn.setToolTip(tr(self.state.language, "tip_compact"))

    def _setup_widget_window(self) -> None:
        self.setWindowTitle(tr(self.state.language, "app_title"))
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(self.state.widget_width, 42)
        self.setWindowOpacity(self.state.widget_opacity / 100.0)

    def _setup_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(2, 2, 2, 2)
        outer.setSpacing(0)

        self.surface = EffectCard(corner_radius=9)
        self.surface.setObjectName("WidgetSurface")

        surface_layout = QVBoxLayout(self.surface)
        surface_layout.setContentsMargins(10, 4, 7, 4)
        surface_layout.setSpacing(3)

        top_row = QHBoxLayout()
        top_row.setSpacing(5)

        self.status_dot = QLabel()
        self.status_dot.setFixedSize(8, 8)
        self.status_dot.setObjectName("StatusDot")

        self.counter_label = QLabel("0")
        self.counter_label.setObjectName("WidgetCounter")
        self.counter_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))

        self.combo_badge = QLabel()
        self.combo_badge.setObjectName("WidgetCombo")
        self.combo_badge.setProperty("fever", False)
        self.combo_badge.setVisible(False)

        info_col = QVBoxLayout()
        info_col.setContentsMargins(0, 0, 0, 0)
        info_col.setSpacing(0)

        self.theme_label = QLabel()
        self.theme_label.setObjectName("WidgetTheme")
        self.theme_label.setAlignment(Qt.AlignmentFlag.AlignRight)

        self.next_label = QLabel()
        self.next_label.setObjectName("WidgetSub")
        self.next_label.setAlignment(Qt.AlignmentFlag.AlignRight)

        info_col.addWidget(self.theme_label)
        info_col.addWidget(self.next_label)

        self.pause_btn = QPushButton("❚❚")
        self.pause_btn.setObjectName("MiniButton")
        self.pause_btn.setFixedSize(20, 20)
        self.pause_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pause_btn.clicked.connect(self._toggle_pause)

        self.expand_btn = QPushButton("☰")
        self.expand_btn.setObjectName("MiniButton")
        self.expand_btn.setFixedSize(20, 20)
        self.expand_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.expand_btn.clicked.connect(self._toggle_details_window)

        self.compact_btn = QPushButton("‹")
        self.compact_btn.setObjectName("MiniButton")
        self.compact_btn.setFixedSize(16, 20)
        self.compact_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.compact_btn.clicked.connect(self.toggle_compact_mode)

        top_row.addWidget(self.status_dot, 0, Qt.AlignmentFlag.AlignVCenter)
        top_row.addWidget(self.counter_label, 0, Qt.AlignmentFlag.AlignVCenter)
        top_row.addWidget(self.combo_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        top_row.addStretch(1)
        top_row.addLayout(info_col)
        top_row.addWidget(self.pause_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        top_row.addWidget(self.expand_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        top_row.addWidget(self.compact_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("WidgetProgress")
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(2)

        surface_layout.addLayout(top_row)
        surface_layout.addWidget(self.progress_bar)
        outer.addWidget(self.surface)

    def _setup_tray(self) -> None:
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(build_tray_icon(self._current_palette.accent))
        self.tray_icon.setContextMenu(self._build_context_menu())
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _build_context_menu(self) -> QMenu:
        lang = self.state.language
        menu = QMenu(self)

        details_action = QAction(tr(lang, "menu_details"), self)
        details_action.triggered.connect(self._show_details_window)

        pause_text = tr(lang, "btn_resume" if self.monitor.is_paused else "btn_pause")
        self.menu_pause_action = QAction(pause_text, self)
        self.menu_pause_action.triggered.connect(self._toggle_pause)

        source_menu = QMenu(tr(lang, "menu_source"), menu)
        source_group = QActionGroup(source_menu)
        source_group.setExclusive(True)
        for key in VALID_SOURCES:
            act = QAction(source_label(lang, key), source_menu, checkable=True)
            act.setChecked(self.state.stage_source == key)
            act.triggered.connect(lambda _chk, k=key: self._set_stage_source(k))
            source_group.addAction(act)
            source_menu.addAction(act)

        settings_action = QAction(tr(lang, "menu_settings"), self)
        settings_action.triggered.connect(self._open_settings)

        achievements_action = QAction(tr(lang, "menu_achievements"), self)
        achievements_action.triggered.connect(self._open_achievements)

        themes_action = QAction(tr(lang, "menu_themes"), self)
        themes_action.triggered.connect(self._open_theme_gallery)

        custom_icons_action = QAction(tr(lang, "menu_custom_icons"), self)
        custom_icons_action.triggered.connect(self._open_custom_icons)

        dnd_action = QAction(tr(lang, "lbl_game_dnd"), self, checkable=True)
        dnd_action.setChecked(self.state.game_mode_dnd)
        dnd_action.triggered.connect(self._toggle_game_dnd)

        compact_action = QAction(tr(lang, "menu_compact_mode"), self, checkable=True)
        compact_action.setChecked(self.state.compact_mode)
        compact_action.triggered.connect(self.toggle_compact_mode)

        reset_session_action = QAction(tr(lang, "menu_reset_session"), self)
        reset_session_action.triggered.connect(self._reset_session)

        quit_action = QAction(tr(lang, "menu_quit"), self)
        quit_action.triggered.connect(self._quit_app)

        menu.addAction(details_action)
        menu.addAction(achievements_action)
        menu.addAction(themes_action)
        menu.addAction(custom_icons_action)
        menu.addSeparator()
        menu.addAction(self.menu_pause_action)
        menu.addAction(compact_action)
        menu.addAction(dnd_action)
        menu.addMenu(source_menu)
        menu.addSeparator()
        menu.addAction(settings_action)
        menu.addAction(reset_session_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        return menu

    def _rebuild_tray_menu(self) -> None:
        self.tray_icon.setContextMenu(self._build_context_menu())

    def _connect_details_window(self) -> None:
        self.details_window.source_selected.connect(self._set_stage_source)
        self.details_window.pause_toggled.connect(self._toggle_pause)
        self.details_window.reset_session_requested.connect(self._reset_session)
        self.details_window.settings_requested.connect(self._open_settings)
        self.details_window.achievements_requested.connect(self._open_achievements)
        self.details_window.themes_requested.connect(self._open_theme_gallery)

    def _connect_monitor(self) -> None:
        self.monitor.click_detected.connect(self._on_click_detected)
        self.monitor.mouse_activity.connect(self._schedule_zorder_check)
        self.monitor.listener_error.connect(self._on_listener_error)

    def _install_win_event_hook(self) -> None:
        if sys.platform != "win32" or _WINEVENTPROC is None or self._win_event_hook is not None:
            return
        try:
            user32 = _configure_win32_user32()
            EVENT_SYSTEM_FOREGROUND = 0x0003
            WINEVENT_OUTOFCONTEXT = 0x0000
            cls_buf = ctypes.create_unicode_buffer(64)

            def _on_fg_change(_hook, _event, fg_hwnd, _id_obj, _id_child, _thread, _time) -> None:
                if not self.isVisible() or not fg_hwnd:
                    return
                # Only re-assert taskbar Z-order when a shell/taskbar surface steals focus
                user32.GetClassNameW(fg_hwnd, cls_buf, 64)
                if cls_buf.value in (
                    "Shell_TrayWnd",
                    "Shell_SecondaryTrayWnd",
                    "Windows.UI.Core.CoreWindow",
                    "Progman",
                ):
                    if not self._zorder_timer.isActive():
                        self._zorder_timer.start(0)

            self._win_event_cb = _WINEVENTPROC(_on_fg_change)
            self._win_event_hook = user32.SetWinEventHook(
                EVENT_SYSTEM_FOREGROUND,
                EVENT_SYSTEM_FOREGROUND,
                0,
                self._win_event_cb,
                0,
                0,
                WINEVENT_OUTOFCONTEXT,
            )
        except Exception:
            self._win_event_hook = None

    def _remove_win_event_hook(self) -> None:
        if sys.platform != "win32" or not self._win_event_hook:
            return
        try:
            user32 = _configure_win32_user32()
            user32.UnhookWinEvent(self._win_event_hook)
        except Exception:
            pass
        self._win_event_hook = None
        self._win_event_cb = None

    def _raise_if_visible(self) -> None:
        if self.isVisible():
            raise_above_taskbar(
                int(self.winId()),
                respect_fullscreen=self.state.game_mode_dnd,
            )

    def _schedule_zorder_check(self) -> None:
        if not self.isVisible():
            return
        # Ignore clicks on regular application windows; only taskbar clicks can bury us
        if not self._taskbar_rect.contains(QCursor.pos()):
            return
        self._zorder_timer.start(20)

    def compute_taskbar_position(self) -> QPoint:
        """Compute the fixed position inside the Windows taskbar."""
        tb = self._taskbar_rect
        if self.state.taskbar_anchor == "left":
            x = tb.left() + self.state.taskbar_right_offset
        else:
            x = tb.right() - self.width() - self.state.taskbar_right_offset
        x = max(tb.left() + 4, min(x, tb.right() - self.width() - 4))
        y = tb.top() + max(0, (tb.height() - self.height()) // 2)
        return QPoint(x, y)

    def snap_to_taskbar(self) -> None:
        """Lock widget strictly to its designated spot on the Windows taskbar."""
        self._taskbar_rect = detect_taskbar_rect()
        target = self.compute_taskbar_position()
        if self.pos() != target:
            self.move(target)

    def _enforce_taskbar_pin(self) -> None:
        self.snap_to_taskbar()
        dnd_now = bool(self.state.game_mode_dnd and _is_foreground_fullscreen())
        if dnd_now != self._fullscreen_dnd_active:
            self._fullscreen_dnd_active = dnd_now
            self.surface.effect_canvas.set_visual_suspended(dnd_now)
            self.details_window.hero_card.effect_canvas.set_visual_suspended(dnd_now)
            if self.details_window.isVisible():
                self._sync_ui(animate_theme=False)
        if self.isVisible() and not dnd_now:
            raise_above_taskbar(
                int(self.winId()),
                respect_fullscreen=self.state.game_mode_dnd,
            )

    def _on_click_detected(self, button_name: str) -> None:
        self._record_clicks(1, button_name, app_name=detect_active_app_name())

    def _record_clicks(
        self,
        count: int,
        button_name: str = "left",
        app_name: str | None = None,
    ) -> None:
        if count <= 0:
            return
        self.session_clicks += count
        self.state.record_click(button_name, count=count, app_name=app_name)
        self.rate_tracker.record(count=count)
        combo_snap = self.combo_tracker.record(count=count)
        if not self._combo_timer.isActive():
            self._combo_timer.start()
        self._apply_combo_visuals(combo_snap)
        unlocked_idx, _, _ = resolve_stage(self._active_theme_clicks(), self._thresholds)
        newly = evaluate_achievements(
            self.state,
            session_clicks=self.session_clicks,
            current_cpm=self.rate_tracker.clicks_per_minute(),
            stage_idx=unlocked_idx,
        )
        self._dirty = True
        self._sync_ui(animate_theme=True)
        if not self._fullscreen_dnd_active:
            self.surface.effect_canvas.trigger_click_pulse()
            if self.details_window.isVisible():
                self.details_window.trigger_click_pulse()
            if newly:
                self.surface.effect_canvas.trigger_stage_up_celebration(
                    self._current_palette.accent,
                    DEFAULT_STAGES[self._current_stage_idx].palette.accent,
                )

    def _on_listener_error(self, message: str) -> None:
        lang = self.state.language
        self.surface.setToolTip(tr(lang, "hook_error_tip", msg=message))
        self.tray_icon.showMessage(
            tr(lang, "app_title"),
            tr(lang, "hook_error_msg", msg=message),
            QSystemTrayIcon.MessageIcon.Warning,
        )

    def _active_theme_clicks(self) -> int:
        if self.state.stage_source == "session":
            return self.session_clicks
        if self.state.stage_source == "total":
            return self.state.total_clicks
        return self.state.today_clicks

    def _set_stage_source(self, source: str) -> None:
        if source not in VALID_SOURCES:
            return
        typed_source: StageSource = source  # type: ignore[assignment]
        if self.state.stage_source == typed_source:
            return
        self.state.stage_source = typed_source
        self._dirty = True
        self._rebuild_tray_menu()
        self._sync_ui(animate_theme=True)

    def _toggle_pause(self) -> None:
        paused = not self.monitor.is_paused
        self.monitor.set_paused(paused)
        self.pause_btn.setText("▶" if paused else "❚❚")
        self._rebuild_tray_menu()
        self.tray_icon.setIcon(build_tray_icon(self._current_palette.accent, paused))
        self._sync_ui(animate_theme=False)

    def _reset_session(self) -> None:
        self.session_clicks = 0
        self.rate_tracker.reset()
        self._sync_ui(animate_theme=True)

    def _toggle_details_window(self) -> None:
        if self.details_window.isVisible():
            self.details_window.hide()
        else:
            self._show_details_window()

    def _show_details_window(self) -> None:
        screen = QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            w = self.details_window.width()
            h = self.details_window.height()
            x = min(max(avail.left() + 8, self.x() + self.width() - w), avail.right() - w - 8)
            y = avail.bottom() - h - 8
            self.details_window.move(x, max(avail.top() + 8, y))

        self.details_window.show()
        self.details_window.raise_()
        self.details_window.activateWindow()
        self._details_dirty = False
        stage = DEFAULT_STAGES[self._current_stage_idx]
        progress = self._current_stage_idx / max(1, len(DEFAULT_STAGES) - 1)
        self.details_window.apply_palette(
            self._current_palette, stage.is_dark, stage.effect_id, stage.border_id, progress
        )

    def _resolve_active_stage(
        self, active_clicks: int, thresholds: list[int]
    ) -> tuple[int, int, ThemeStage, int | None]:
        unlocked_idx, unlocked_stage, next_threshold = resolve_stage(active_clicks, thresholds)
        pinned_id = self.state.pinned_theme_id
        if pinned_id:
            for idx, st in enumerate(DEFAULT_STAGES):
                if st.id == pinned_id and idx <= unlocked_idx:
                    return unlocked_idx, idx, st, next_threshold
        return unlocked_idx, unlocked_idx, unlocked_stage, next_threshold

    def toggle_compact_mode(self) -> None:
        self.state.compact_mode = not self.state.compact_mode
        self._dirty = True
        self._apply_compact_geometry()
        self.snap_to_taskbar()
        self._rebuild_tray_menu()
        self._sync_ui(animate_theme=False)

    def _apply_combo_visuals(self, snap: ComboSnapshot) -> None:
        self.surface.effect_canvas.set_combo_heat(snap.heat, snap.fever)
        if self.details_window.isVisible():
            self.details_window.hero_card.effect_canvas.set_combo_heat(
                snap.heat, snap.fever
            )
            self.details_window.update_combo(snap)
        if snap.multiplier >= 2:
            self.combo_badge.setText(f"🔥x{snap.multiplier}" if snap.fever else f"x{snap.multiplier}")
            if not self.combo_badge.isVisible():
                self.combo_badge.setVisible(True)
                if self.state.compact_mode:
                    self._apply_compact_geometry()
                    self.snap_to_taskbar()
            if bool(self.combo_badge.property("fever")) != snap.fever:
                self.combo_badge.setProperty("fever", snap.fever)
                self.combo_badge.style().unpolish(self.combo_badge)
                self.combo_badge.style().polish(self.combo_badge)
        elif self.combo_badge.isVisible():
            self.combo_badge.setVisible(False)
            if self.state.compact_mode:
                self._apply_compact_geometry()
                self.snap_to_taskbar()

    def _on_combo_tick(self, now: float | None = None) -> None:
        snap = self.combo_tracker.tick(now)
        self._apply_combo_visuals(snap)
        if snap.heat <= 0.0:
            self._combo_timer.stop()

    def _toggle_game_dnd(self) -> None:
        self.state.game_mode_dnd = not self.state.game_mode_dnd
        if not self.state.game_mode_dnd and self._fullscreen_dnd_active:
            self._fullscreen_dnd_active = False
            self.surface.effect_canvas.set_visual_suspended(False)
            self.details_window.hero_card.effect_canvas.set_visual_suspended(False)
        self._dirty = True
        self._rebuild_tray_menu()
        self._sync_ui(animate_theme=False)

    def _reload_sprites(self) -> None:
        self.sprite_bank.load_from_dir(self._sprites_dir)
        self.surface.effect_canvas.set_sprite_bank(self.sprite_bank)
        self.details_window.hero_card.effect_canvas.set_sprite_bank(self.sprite_bank)
        self._sync_ui(animate_theme=False)

    def _apply_pinned_theme(self, theme_id: object) -> None:
        self.state.pinned_theme_id = str(theme_id) if isinstance(theme_id, str) else None
        self._dirty = True
        self._style_dirty = True
        self.store.save(self.state)
        self._sync_ui(animate_theme=True)

    def _open_achievements(self) -> None:
        parent = self.details_window if self.details_window.isVisible() else self
        unlocked_idx, _ = resolve_stage(self._active_theme_clicks(), self._thresholds)[:2]
        evaluate_achievements(
            self.state,
            session_clicks=self.session_clicks,
            current_cpm=self.rate_tracker.clicks_per_minute(),
            stage_idx=unlocked_idx,
        )
        stage = DEFAULT_STAGES[self._current_stage_idx]
        dlg = AchievementsDialog(
            state=self.state,
            session_clicks=self.session_clicks,
            unlocked_stage_idx=unlocked_idx,
            palette=self._current_palette,
            is_dark=stage.is_dark,
            parent=parent,
        )
        dlg.exec()

    def _open_theme_gallery(self) -> None:
        parent = self.details_window if self.details_window.isVisible() else self
        unlocked_idx, display_idx, _, _ = self._resolve_active_stage(
            self._active_theme_clicks(), self._thresholds
        )
        dlg = ThemeGalleryDialog(
            state=self.state,
            thresholds=self._thresholds,
            unlocked_stage_idx=unlocked_idx,
            active_stage_idx=display_idx,
            sprite_bank=self.sprite_bank,
            parent=parent,
        )
        dlg.theme_selected.connect(self._apply_pinned_theme)
        dlg.exec()

    def _open_custom_icons(self) -> None:
        parent = self.details_window if self.details_window.isVisible() else self
        stage = DEFAULT_STAGES[self._current_stage_idx]
        custom_count = len(list_custom_icons(self._sprites_dir))
        builtin_count = max(0, self.sprite_bank.total_count - custom_count)
        dlg = CustomIconsDialog(
            sprites_dir=self._sprites_dir,
            builtin_count=builtin_count,
            lang=self.state.language,
            fonts=self.state.fonts,
            palette=self._current_palette,
            is_dark=stage.is_dark,
            parent=parent,
        )
        dlg.icons_changed.connect(self._reload_sprites)
        dlg.exec()

    def _apply_imported_state(self, imported: AppState) -> None:
        self.state = imported
        self._thresholds = normalize_thresholds(self.state.thresholds)
        self._dirty = False
        self._style_dirty = True
        self.store.save(self.state)
        self.setFixedSize(self.state.widget_width, 42)
        self.setWindowOpacity(self.state.widget_opacity / 100.0)
        self.snap_to_taskbar()
        self._rebuild_tray_menu()
        self._sync_ui(animate_theme=False)

    def _open_settings(self) -> None:
        parent = self.details_window if self.details_window.isVisible() else self
        initial_autostart = is_autostart_enabled()
        dialog = SettingsDialog(
            state=self.state,
            palette=self._current_palette,
            on_reset_all=self._reset_all_stats,
            autostart_enabled=initial_autostart,
            on_open_custom_icons=self._open_custom_icons,
            on_state_imported=self._apply_imported_state,
            parent=parent,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.state.thresholds = dialog.result_thresholds()
            self._thresholds = normalize_thresholds(self.state.thresholds)
            self.state.stage_source = dialog.result_source()
            self.state.taskbar_right_offset = dialog.result_taskbar_offset()
            self.state.taskbar_anchor = dialog.result_anchor()
            self.state.widget_width = dialog.result_widget_width()
            self.state.widget_opacity = dialog.result_widget_opacity()
            self.state.language = dialog.result_language()
            self.state.show_anime_characters = dialog.result_show_anime()
            self.state.anime_pack_filter = dialog.result_anime_pack()
            self.state.anime_scale = dialog.result_anime_scale()
            self.state.anime_density = dialog.result_anime_density()
            self.state.anime_speed = dialog.result_anime_speed()
            self.state.game_mode_dnd = dialog.result_game_dnd()
            self.state.fonts = dialog.result_fonts()
            new_autostart = dialog.result_autostart()
            if new_autostart != initial_autostart:
                main_script = Path(__file__).resolve().parent.parent / "main.py"
                set_autostart_enabled(new_autostart, script_path=main_script)
            self._dirty = True
            self._style_dirty = True
            self.store.save(self.state)
            self.setFixedSize(self.state.widget_width, 42)
            self.setWindowOpacity(self.state.widget_opacity / 100.0)
            self.snap_to_taskbar()
            self._rebuild_tray_menu()
            self._sync_ui(animate_theme=True)

    def _reset_all_stats(self) -> None:
        self.session_clicks = 0
        self.rate_tracker.reset()
        self.state.reset_all_stats()
        self.combo_tracker.reset()
        self._combo_timer.stop()
        self._apply_combo_visuals(self.combo_tracker.snapshot())
        self._dirty = False
        self.store.save(self.state)
        self._sync_ui(animate_theme=True)

    def _refresh_tooltips(self) -> None:
        lang = self.state.language
        active_clicks = self._active_theme_clicks()
        _, stage_idx, stage, _ = self._resolve_active_stage(
            active_clicks, self._thresholds
        )
        theme_name = stage.localized_name(lang)
        cpm = self.rate_tracker.clicks_per_minute()
        surface_tip = tr(
            lang,
            "widget_tooltip",
            idx=stage_idx + 1,
            total=len(DEFAULT_STAGES),
            theme=theme_name,
            effect=stage.localized_effect(lang),
            source=short_source_label(lang, self.state.stage_source),
            cpm=format_count(cpm),
            session=format_count(self.session_clicks),
            today=format_count(self.state.today_clicks),
            total_clicks=format_count(self.state.total_clicks),
        )
        if surface_tip != self._last_surface_tooltip:
            self._last_surface_tooltip = surface_tip
            self.surface.setToolTip(surface_tip)
        tray_tip = tr(
            lang,
            "tray_tooltip",
            today=format_count(self.state.today_clicks),
            theme=theme_name,
        )
        if tray_tip != self._last_tray_tooltip:
            self._last_tray_tooltip = tray_tip
            self.tray_icon.setToolTip(tray_tip)
        self._tooltips_dirty = False

    def _refresh_rate_and_day(self) -> None:
        if self.state.roll_day_if_needed():
            self._dirty = True
            self._sync_ui(animate_theme=True)
            return
        if self._tooltips_dirty:
            self._refresh_tooltips()
        if self._tray_icon_dirty:
            self._tray_icon_dirty = False
            self._last_tray_icon_ts = time.monotonic()
            self.tray_icon.setIcon(
                build_tray_icon(self._current_palette.accent, self.monitor.is_paused)
            )
        if self.details_window.isVisible():
            cpm = self.rate_tracker.clicks_per_minute()
            self.details_window.rate_label.setText(
                tr(self.state.language, "cpm_unit", cpm=format_count(cpm))
            )

    def _sync_ui(self, animate_theme: bool) -> None:
        lang = self.state.language
        target_family = resolved_font_family(lang, self.state.fonts)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            if app.font().family() != target_family:
                app.setFont(QFont(target_family, 9))
        if self.counter_label.font().family() != target_family:
            self.counter_label.setFont(QFont(target_family, 12, QFont.Weight.Bold))
        active_clicks = self._active_theme_clicks()
        thresholds = self._thresholds
        _, stage_idx, stage, next_threshold = self._resolve_active_stage(
            active_clicks, thresholds
        )
        paused = self.monitor.is_paused
        cpm = self.rate_tracker.clicks_per_minute()
        theme_name = stage.localized_name(lang)

        self.setWindowTitle(tr(lang, "app_title"))
        self.pause_btn.setToolTip(tr(lang, "tip_pause"))
        self.expand_btn.setToolTip(tr(lang, "tip_expand"))

        self.counter_label.setText(format_count(active_clicks))
        self.theme_label.setText(theme_name)

        current_floor = thresholds[stage_idx]
        if next_threshold is None:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100)
            self.next_label.setText(tr(lang, "widget_max"))
        else:
            span = max(1, next_threshold - current_floor)
            progressed = max(0, active_clicks - current_floor)
            remaining = max(0, next_threshold - active_clicks)
            self.progress_bar.setRange(0, span)
            self.progress_bar.setValue(min(span, progressed))
            self.next_label.setText(
                tr(lang, "widget_next", remaining=format_count(remaining))
            )

        self.surface.effect_canvas.set_paused(paused)
        self.surface.effect_canvas.set_show_anime(self.state.show_anime_characters)
        self.surface.effect_canvas.set_anime_settings(
            self.state.anime_pack_filter,
            self.state.anime_scale,
            self.state.anime_density,
            self.state.anime_speed,
        )
        self.details_window.hero_card.effect_canvas.set_show_anime(
            self.state.show_anime_characters
        )
        self.details_window.hero_card.effect_canvas.set_anime_settings(
            self.state.anime_pack_filter,
            self.state.anime_scale,
            self.state.anime_density,
            self.state.anime_speed,
        )

        self._tooltips_dirty = True
        if not animate_theme:
            self._refresh_tooltips()

        self.details_window.sync_content(
            state=self.state,
            session_clicks=self.session_clicks,
            active_clicks=active_clicks,
            stage_idx=stage_idx,
            stage=stage,
            next_threshold=next_threshold,
            thresholds=thresholds,
            cpm=cpm,
            paused=paused,
            dnd_active=self._fullscreen_dnd_active,
            combo=self.combo_tracker.snapshot(),
        )
        self._apply_compact_geometry()
        self.snap_to_taskbar()

        if stage_idx != self._current_stage_idx or not animate_theme:
            stage_changed = animate_theme and stage_idx != self._current_stage_idx
            old_accent = self._current_palette.accent
            self._current_stage_idx = stage_idx
            self._transition_to_stage(stage_idx, animate=animate_theme)
            self._style_dirty = False
            if stage_changed:
                new_accent = stage.palette.accent
                self.surface.effect_canvas.trigger_stage_up_celebration(
                    old_accent, new_accent
                )
                self.details_window.hero_card.effect_canvas.trigger_stage_up_celebration(
                    old_accent, new_accent
                )
        elif self._style_dirty:
            self._style_dirty = False
            self._apply_palette(self._current_palette)

    def _transition_to_stage(self, stage_idx: int, animate: bool) -> None:
        stage = DEFAULT_STAGES[stage_idx]
        now = time.monotonic()
        if not animate or now - self._last_tray_icon_ts >= 0.25:
            self._last_tray_icon_ts = now
            self._tray_icon_dirty = False
            self.tray_icon.setIcon(
                build_tray_icon(stage.palette.accent, self.monitor.is_paused)
            )
        else:
            self._tray_icon_dirty = True

        if not animate:
            self._theme_anim.stop()
            self._current_palette = stage.palette
            self._apply_palette(self._current_palette)
            return

        self._theme_anim.stop()
        self._anim_bucket = -1
        self._start_palette = self._current_palette
        self._target_palette = stage.palette
        self._theme_anim.setStartValue(0.0)
        self._theme_anim.setEndValue(1.0)
        self._theme_anim.start()

    def _on_theme_anim_step(self, value: float) -> None:
        v = float(value)
        # Quantize QSS re-parsing to 5 milestones (0, 25, 50, 75, 100%) so transitions stay silky
        bucket = 4 if v >= 0.999 else min(3, int(v * 4.0))
        if bucket == self._anim_bucket:
            return
        self._anim_bucket = bucket
        self._current_palette = interpolate_palette(
            self._start_palette, self._target_palette, bucket / 4.0
        )
        self._apply_palette(self._current_palette)

    def _apply_palette(self, p: ThemePalette) -> None:
        dot_color = "#94A3B8" if self.monitor.is_paused else p.accent
        if dot_color != self._last_dot_color:
            self._last_dot_color = dot_color
            self.status_dot.setStyleSheet(
                f"background-color: {dot_color}; border-radius: 4px;"
            )

        font_css = ui_font_css(self.state.language, self.state.fonts)
        surface_style_key = (p, font_css)
        if surface_style_key != self._last_surface_style_key:
            self._last_surface_style_key = surface_style_key
            self.surface.setStyleSheet(
                f"""
            QFrame#WidgetSurface {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p.card_bg}, stop:1 {p.card_bg_alt});
                border: none;
                border-radius: 9px;
                font-family: {font_css};
            }}
            QLabel {{
                font-family: {font_css};
            }}
            QLabel#WidgetCounter {{
                color: {p.text_primary};
                letter-spacing: -0.4px;
            }}
            QLabel#WidgetCombo {{
                background-color: {p.badge_bg};
                color: {p.badge_text};
                border-radius: 5px;
                padding: 1px 4px;
                font-size: 9px;
                font-weight: 800;
            }}
            QLabel#WidgetCombo[fever="true"] {{
                background-color: #F97316;
                color: #FFFFFF;
            }}
            QLabel#WidgetTheme {{
                color: {p.badge_text};
                font-size: 10px;
                font-weight: 700;
            }}
            QLabel#WidgetSub {{
                color: {p.text_secondary};
                font-size: 9px;
            }}
            QPushButton#MiniButton {{
                background-color: {p.button_bg};
                color: {p.text_secondary};
                border: 1px solid {p.button_border};
                border-radius: 5px;
                font-size: 9px;
                font-weight: 700;
                padding: 0px;
            }}
            QPushButton#MiniButton:hover {{
                background-color: {p.button_hover};
                color: {p.text_primary};
            }}
            QProgressBar#WidgetProgress {{
                background-color: {p.progress_bg};
                border: none;
                border-radius: 1px;
            }}
            QProgressBar#WidgetProgress::chunk {{
                background-color: {p.progress_fill};
                border-radius: 1px;
            }}
            """
            )

        stage = DEFAULT_STAGES[self._current_stage_idx]
        progress = self._current_stage_idx / max(1, len(DEFAULT_STAGES) - 1)
        effect_key = (stage.effect_id, p, stage.is_dark, stage.border_id, round(progress, 3))
        if effect_key != self._last_surface_effect_key:
            self._last_surface_effect_key = effect_key
            self.surface.effect_canvas.set_effect(
                stage.effect_id, p, stage.is_dark, stage.border_id, progress
            )
        if self.details_window.isVisible():
            self.details_window.apply_palette(
                p, stage.is_dark, stage.effect_id, stage.border_id, progress
            )
        else:
            self._details_dirty = True

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._toggle_details_window()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def contextMenuEvent(self, event) -> None:  # type: ignore[override]
        menu = self._build_context_menu()
        menu.exec(event.globalPos())

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        hwnd = int(self.winId())
        apply_no_activate_style(hwnd)
        self._install_win_event_hook()
        self.snap_to_taskbar()
        raise_above_taskbar(hwnd, force=True)

    def _flush_if_dirty(self) -> None:
        if self._dirty:
            self.store.save(self.state)
            self._dirty = False

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show()
            self.snap_to_taskbar()
            raise_above_taskbar(int(self.winId()))
        elif reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_details_window()

    def _quit_app(self) -> None:
        self.close()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.monitor.stop()
        self._remove_win_event_hook()
        self._save_timer.stop()
        self._rate_timer.stop()
        self._pin_timer.stop()
        self._zorder_timer.stop()
        self._combo_timer.stop()
        self.store.save(self.state)
        self.details_window.hide()
        self.tray_icon.hide()
        event.accept()
        QApplication.quit()
