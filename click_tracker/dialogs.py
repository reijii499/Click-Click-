"""Dialogs for achievements, 500-theme browser, and custom circular icons."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from .achievements import ACHIEVEMENTS, achievement_progress
from .anime_sprites import (
    AnimeSpriteBank,
    delete_custom_icon,
    import_custom_circle_icon,
    list_custom_icons,
)
from .effects import EffectCard
from .i18n import tr
from .storage import AppState
from .themes import DEFAULT_STAGES, ThemePalette
from .ui_helpers import (
    apply_windows_titlebar_theme,
    base_dialog_stylesheet,
    build_color_dot_icon,
    format_count,
    ui_font_css,
)


class DailyActivityChart(QWidget):
    """Lightweight themed bar chart displaying 7 or 30 days of click history."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumHeight(36)
        self._series: list[tuple[str, int]] = []
        self._bar_color = QColor("#2563EB")
        self._today_color = QColor("#1D4ED8")
        self._empty_color = QColor("#E2E8F0")

    def set_data(
        self, series: list[tuple[str, int]], palette: ThemePalette
    ) -> None:
        self._series = list(series)
        self._bar_color = QColor(palette.badge_text)
        self._today_color = QColor(palette.accent)
        self._empty_color = QColor(palette.progress_bg)
        self.update()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if self._series and self.width() > 4:
            idx = int(event.position().x() / max(1.0, self.width()) * len(self._series))
            idx = max(0, min(len(self._series) - 1, idx))
            day_str, clicks = self._series[idx]
            QToolTip.showText(
                event.globalPosition().toPoint(),
                f"{day_str}: {format_count(clicks)}",
                self,
            )
        super().mouseMoveEvent(event)

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        if not self._series:
            return
        w = float(self.width())
        h = float(self.height())
        if w <= 4 or h <= 4:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)

        n = len(self._series)
        max_val = max(1, *(cnt for _day, cnt in self._series))
        gap = 2.0 if n > 14 else 4.0
        slot_w = w / n
        bar_w = max(2.0, slot_w - gap)

        for idx, (_day, cnt) in enumerate(self._series):
            x = idx * slot_w + (slot_w - bar_w) * 0.5
            is_today = idx == n - 1
            if cnt <= 0:
                bh = 3.0
                col = QColor(self._empty_color)
            else:
                bh = max(4.0, (cnt / max_val) * (h - 2.0))
                col = QColor(self._today_color if is_today else self._bar_color)
            y = h - bh
            painter.setBrush(col)
            painter.drawRoundedRect(QRectF(x, y, bar_w, bh), 2.0, 2.0)


class AchievementsDialog(QDialog):
    """Modal window displaying unlocked badges and progress toward remaining achievements."""

    def __init__(
        self,
        *,
        state: AppState,
        session_clicks: int,
        unlocked_stage_idx: int,
        palette: ThemePalette,
        is_dark: bool,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setModal(True)
        self.setMinimumSize(460, 500)
        self.resize(500, 560)
        lang = state.language

        self.setWindowTitle(tr(lang, "ach_title"))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        unlocked_count = sum(1 for a in ACHIEVEMENTS if a.id in state.unlocked_achievements)
        self.summary_label = QLabel(
            tr(
                lang,
                "ach_summary",
                unlocked=unlocked_count,
                total=len(ACHIEVEMENTS),
                max_cpm=format_count(state.max_cpm),
            )
        )
        self.summary_label.setObjectName("SectionLabel")
        layout.addWidget(self.summary_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        container.setObjectName("AchContainer")
        cards_layout = QVBoxLayout(container)
        cards_layout.setContentsMargins(0, 0, 4, 0)
        cards_layout.setSpacing(8)

        for ach in ACHIEVEMENTS:
            unlocked_date = state.unlocked_achievements.get(ach.id)
            cur = min(
                ach.target,
                achievement_progress(ach, state, session_clicks, unlocked_stage_idx),
            )

            card = QFrame()
            card.setObjectName("Card")
            row = QHBoxLayout(card)
            row.setContentsMargins(12, 10, 12, 10)
            row.setSpacing(10)

            icon_lbl = QLabel(ach.icon)
            icon_lbl.setFixedWidth(28)
            icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_lbl.setStyleSheet("font-size: 20px;")

            info_col = QVBoxLayout()
            info_col.setSpacing(3)

            title_row = QHBoxLayout()
            title_lbl = QLabel(ach.localized_title(lang))
            title_lbl.setObjectName("SectionLabel")
            status_lbl = QLabel(
                tr(lang, "ach_unlocked", date=unlocked_date)
                if unlocked_date
                else tr(
                    lang,
                    "ach_locked",
                    current=format_count(cur),
                    target=format_count(ach.target),
                )
            )
            status_lbl.setObjectName("MutedLabel")
            if unlocked_date:
                status_lbl.setStyleSheet(
                    f"background-color: {palette.badge_bg}; color: {palette.badge_text}; "
                    "border-radius: 999px; padding: 2px 8px; font-size: 11px; font-weight: 700;"
                )
            title_row.addWidget(title_lbl, 1)
            title_row.addWidget(status_lbl)

            desc_lbl = QLabel(ach.localized_desc(lang))
            desc_lbl.setObjectName("MutedLabel")

            bar = QProgressBar()
            bar.setTextVisible(False)
            bar.setFixedHeight(5)
            bar.setRange(0, max(1, ach.target))
            bar.setValue(ach.target if unlocked_date else cur)

            info_col.addLayout(title_row)
            info_col.addWidget(desc_lbl)
            info_col.addWidget(bar)

            row.addWidget(icon_lbl)
            row.addLayout(info_col, 1)
            cards_layout.addWidget(card)

        cards_layout.addStretch(1)
        scroll.setWidget(container)
        layout.addWidget(scroll, 1)

        close_row = QHBoxLayout()
        close_row.addStretch(1)
        self.close_btn = QPushButton("OK")
        self.close_btn.setObjectName("PrimaryButton")
        self.close_btn.clicked.connect(self.accept)
        close_row.addWidget(self.close_btn)
        layout.addLayout(close_row)

        font_css = ui_font_css(lang, state.fonts)
        self.setStyleSheet(
            base_dialog_stylesheet(palette, font_css)
            + "QScrollArea, QWidget#AchContainer { background: transparent; }"
        )
        apply_windows_titlebar_theme(int(self.winId()), is_dark)


class ThemeGalleryDialog(QDialog):
    """Interactive gallery of all 500 themes with live animated preview & pinning."""

    theme_selected = Signal(object)

    def __init__(
        self,
        *,
        state: AppState,
        thresholds: list[int],
        unlocked_stage_idx: int,
        active_stage_idx: int,
        sprite_bank: AnimeSpriteBank,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setModal(True)
        self.setMinimumSize(620, 560)
        self.resize(660, 620)
        self._lang = state.language
        self._fonts = state.fonts
        self._thresholds = thresholds
        self._unlocked_stage_idx = unlocked_stage_idx
        self._pinned_theme_id = state.pinned_theme_id
        self._selected_idx = max(0, min(len(DEFAULT_STAGES) - 1, active_stage_idx))
        self._row_to_stage: list[int] = []

        self.setWindowTitle(tr(self._lang, "gallery_title"))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        # Live preview banner
        self.preview_card = EffectCard(corner_radius=12)
        self.preview_card.setObjectName("HeroCard")
        self.preview_card.effect_canvas.set_sprite_bank(sprite_bank)
        self.preview_card.effect_canvas.set_show_anime(state.show_anime_characters)
        preview_layout = QVBoxLayout(self.preview_card)
        preview_layout.setContentsMargins(16, 14, 16, 14)
        preview_layout.setSpacing(4)

        self.preview_title = QLabel()
        self.preview_title.setObjectName("SectionLabel")
        self.preview_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_meta = QLabel()
        self.preview_meta.setObjectName("MutedLabel")
        self.preview_meta.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(self.preview_title)
        preview_layout.addWidget(self.preview_meta)
        layout.addWidget(self.preview_card)

        # Filter controls
        filter_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(tr(self._lang, "gallery_search"))
        self.search_input.textChanged.connect(self._rebuild_rows)
        self.only_unlocked_cb = QCheckBox(tr(self._lang, "gallery_only_unlocked"))
        self.only_unlocked_cb.toggled.connect(self._rebuild_rows)
        filter_row.addWidget(self.search_input, 1)
        filter_row.addWidget(self.only_unlocked_cb)
        layout.addLayout(filter_row)

        # 500-theme table
        self.table = QTableWidget(0, 5, self)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setDefaultSectionSize(26)
        self.table.setHorizontalHeaderLabels(
            [
                tr(self._lang, "col_num"),
                tr(self._lang, "col_theme"),
                tr(self._lang, "col_effect"),
                tr(self._lang, "col_clicks"),
                "",
            ]
        )
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(0, 44)
        self.table.setColumnWidth(3, 86)
        self.table.setColumnWidth(4, 108)
        self.table.currentCellChanged.connect(self._on_row_changed)
        layout.addWidget(self.table, 1)

        footer = QHBoxLayout()
        self.status_label = QLabel()
        self.status_label.setObjectName("MutedLabel")
        self.auto_btn = QPushButton(tr(self._lang, "gallery_auto_theme"))
        self.auto_btn.clicked.connect(self._apply_auto)
        self.apply_btn = QPushButton(tr(self._lang, "gallery_apply_theme"))
        self.apply_btn.setObjectName("PrimaryButton")
        self.apply_btn.clicked.connect(self._apply_selected)
        footer.addWidget(self.status_label, 1)
        footer.addWidget(self.auto_btn)
        footer.addWidget(self.apply_btn)
        layout.addLayout(footer)

        self._rebuild_rows()
        init_stage = DEFAULT_STAGES[self._selected_idx]
        font_css = ui_font_css(self._lang, self._fonts)
        self.setStyleSheet(base_dialog_stylesheet(init_stage.palette, font_css))
        apply_windows_titlebar_theme(int(self.winId()), init_stage.is_dark)
        self._update_preview(self._selected_idx)
        self._refresh_status_label()

    def _rebuild_rows(self) -> None:
        query = self.search_input.text().strip().lower()
        only_unlocked = self.only_unlocked_cb.isChecked()
        lang = self._lang

        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        self._row_to_stage.clear()

        select_row = 0
        for idx, stage in enumerate(DEFAULT_STAGES):
            unlocked = idx <= self._unlocked_stage_idx
            if only_unlocked and not unlocked:
                continue
            name = stage.localized_name(lang)
            eff = f"{stage.localized_effect(lang)} • {stage.localized_border(lang)}"
            if query and query not in name.lower() and query not in eff.lower() and query != str(idx + 1):
                continue

            row = self.table.rowCount()
            self.table.insertRow(row)
            self._row_to_stage.append(idx)
            if idx == self._selected_idx:
                select_row = row

            num_item = QTableWidgetItem(str(idx + 1))
            num_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            name_item = QTableWidgetItem(build_color_dot_icon(stage.palette.accent), name)
            eff_item = QTableWidgetItem(eff)

            req = self._thresholds[idx] if idx < len(self._thresholds) else stage.default_threshold
            req_item = QTableWidgetItem(format_count(req))
            req_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            tag = (
                tr(lang, "gallery_unlocked_tag")
                if unlocked
                else tr(lang, "gallery_locked_tag", req=format_count(req))
            )
            state_item = QTableWidgetItem(tag)
            state_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table.setItem(row, 0, num_item)
            self.table.setItem(row, 1, name_item)
            self.table.setItem(row, 2, eff_item)
            self.table.setItem(row, 3, req_item)
            self.table.setItem(row, 4, state_item)

        self.table.blockSignals(False)
        self.table.setUpdatesEnabled(True)
        if self._row_to_stage:
            self.table.selectRow(min(select_row, len(self._row_to_stage) - 1))

    def _on_row_changed(self, current_row: int, *_extra) -> None:
        if 0 <= current_row < len(self._row_to_stage):
            stage_idx = self._row_to_stage[current_row]
            self._selected_idx = stage_idx
            self._update_preview(stage_idx)

    def _update_preview(self, stage_idx: int) -> None:
        stage = DEFAULT_STAGES[stage_idx]
        p = stage.palette
        progress = stage_idx / max(1, len(DEFAULT_STAGES) - 1)
        self.preview_card.effect_canvas.set_effect(
            stage.effect_id, p, stage.is_dark, stage.border_id, progress
        )
        self.preview_card.setStyleSheet(
            f"""
            QFrame#HeroCard {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p.card_bg}, stop:1 {p.card_bg_alt});
                border: none;
                border-radius: 10px;
            }}
            QLabel {{
                color: {p.text_primary};
            }}
            QLabel#MutedLabel {{
                color: {p.text_secondary};
            }}
            """
        )
        self.preview_title.setText(
            tr(
                self._lang,
                "theme_badge",
                idx=stage_idx + 1,
                total=len(DEFAULT_STAGES),
                name=stage.localized_name(self._lang),
            )
        )
        self.preview_meta.setText(
            tr(
                self._lang,
                "effect_caption",
                desc=stage.localized_description(self._lang),
                effect=stage.localized_effect(self._lang),
                border=stage.localized_border(self._lang),
            )
        )
        self.apply_btn.setEnabled(stage_idx <= self._unlocked_stage_idx)

    def _apply_selected(self) -> None:
        if self._selected_idx > self._unlocked_stage_idx:
            return
        stage = DEFAULT_STAGES[self._selected_idx]
        self._pinned_theme_id = stage.id
        self.theme_selected.emit(stage.id)
        self._refresh_status_label()

    def _apply_auto(self) -> None:
        self._pinned_theme_id = None
        self.theme_selected.emit(None)
        self._refresh_status_label()

    def _refresh_status_label(self) -> None:
        if self._pinned_theme_id:
            for idx, st in enumerate(DEFAULT_STAGES):
                if st.id == self._pinned_theme_id:
                    self.status_label.setText(
                        tr(
                            self._lang,
                            "gallery_status_pinned",
                            idx=idx + 1,
                            name=st.localized_name(self._lang),
                        )
                    )
                    self.auto_btn.setEnabled(True)
                    return
        self.status_label.setText(tr(self._lang, "gallery_status_auto"))
        self.auto_btn.setEnabled(False)


class CustomIconsDialog(QDialog):
    """Manager dialog to import user PNG/JPG images as circular anime portraits."""

    icons_changed = Signal()

    def __init__(
        self,
        *,
        sprites_dir: Path,
        builtin_count: int,
        lang: str,
        fonts: dict[str, str],
        palette: ThemePalette,
        is_dark: bool,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setModal(True)
        self.setMinimumSize(460, 420)
        self.resize(500, 460)
        self._sprites_dir = sprites_dir
        self._builtin_count = builtin_count
        self._lang = lang

        self.setWindowTitle(tr(lang, "icons_title"))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        self.hint_label = QLabel()
        self.hint_label.setObjectName("MutedLabel")
        self.hint_label.setWordWrap(True)
        layout.addWidget(self.hint_label)

        self.list_widget = QListWidget()
        self.list_widget.setViewMode(QListWidget.ViewMode.IconMode)
        self.list_widget.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list_widget.setIconSize(QSize(72, 72))
        self.list_widget.setGridSize(QSize(96, 98))
        self.list_widget.setSpacing(6)
        layout.addWidget(self.list_widget, 1)

        self.empty_label = QLabel(tr(lang, "icons_empty"))
        self.empty_label.setObjectName("MutedLabel")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label)

        btn_row = QHBoxLayout()
        self.add_btn = QPushButton(tr(lang, "icons_add"))
        self.add_btn.setObjectName("PrimaryButton")
        self.add_btn.clicked.connect(self._add_icons)

        self.delete_btn = QPushButton(tr(lang, "icons_delete"))
        self.delete_btn.setObjectName("DangerButton")
        self.delete_btn.clicked.connect(self._delete_selected)

        self.close_btn = QPushButton("OK")
        self.close_btn.clicked.connect(self.accept)

        btn_row.addWidget(self.add_btn)
        btn_row.addWidget(self.delete_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(self.close_btn)
        layout.addLayout(btn_row)

        self.setStyleSheet(base_dialog_stylesheet(palette, ui_font_css(lang, fonts)))
        apply_windows_titlebar_theme(int(self.winId()), is_dark)
        self._refresh_list()

    def _refresh_list(self) -> None:
        self.list_widget.clear()
        paths = list_custom_icons(self._sprites_dir)
        for p in paths:
            item = QListWidgetItem(QIcon(str(p)), p.stem.replace("custom_", ""))
            item.setData(Qt.ItemDataRole.UserRole, str(p))
            self.list_widget.addItem(item)

        self.empty_label.setVisible(len(paths) == 0)
        self.delete_btn.setEnabled(len(paths) > 0)
        self.hint_label.setText(
            tr(
                self._lang,
                "icons_hint",
                builtin=self._builtin_count,
                custom=len(paths),
            )
        )

    def _add_icons(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            tr(self._lang, "icons_add"),
            "",
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)",
        )
        if not files:
            return
        added = 0
        for file_str in files:
            if import_custom_circle_icon(Path(file_str), self._sprites_dir) is not None:
                added += 1
        if added > 0:
            self._refresh_list()
            self.icons_changed.emit()

    def _delete_selected(self) -> None:
        item = self.list_widget.currentItem()
        if item is None:
            return
        raw_path = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(raw_path, str) and delete_custom_icon(Path(raw_path), self._sprites_dir):
            self._refresh_list()
            self.icons_changed.emit()
