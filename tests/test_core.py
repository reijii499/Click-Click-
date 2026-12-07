"""Unit and UI integration tests for the Click Tracker taskbar widget."""

from __future__ import annotations

from dataclasses import fields
from pathlib import Path
import re

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication
from pynput import mouse

from click_tracker.anime_sprites import AnimeSpriteBank
from click_tracker.autostart import (
    build_startup_command,
    is_autostart_enabled,
    set_autostart_enabled,
)
from click_tracker.effects import BORDER_NAMES, EFFECT_NAMES, EffectCanvas
from click_tracker.storage import DEFAULT_FONTS, AppState, StateStore
from click_tracker.themes import (
    DEFAULT_STAGES,
    build_uniform_thresholds,
    default_thresholds,
    interpolate_hex,
    interpolate_palette,
    normalize_thresholds,
    resolve_stage,
)
from click_tracker.tracker import ClickRateTracker, GlobalClickMonitor, map_button_name
from click_tracker.ui import (
    ClickWidgetWindow,
    SettingsDialog,
    available_fonts_for_language,
    detect_taskbar_rect,
    raise_above_taskbar,
    ui_font_css,
)

HEX_RE = re.compile(r"^#[0-9A-F]{6}$")


def _ensure_qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_five_hundred_bilingual_themes_are_unique_and_valid() -> None:
    assert len(DEFAULT_STAGES) == 500
    ids = [s.id for s in DEFAULT_STAGES]
    names_ru = [s.name_ru for s in DEFAULT_STAGES]
    names_en = [s.name_en for s in DEFAULT_STAGES]
    names_ja = [s.name_ja for s in DEFAULT_STAGES]
    assert len(set(ids)) == 500
    assert len(set(names_ru)) == 500
    assert len(set(names_en)) == 500
    assert len(set(names_ja)) == 500

    thresholds = default_thresholds()
    assert len(thresholds) == 500
    assert thresholds[0] == 0
    assert all(thresholds[i] > thresholds[i - 1] for i in range(1, 500))

    for stage in DEFAULT_STAGES:
        assert stage.localized_name("ru") == stage.name_ru
        assert stage.localized_name("en") == stage.name_en
        assert stage.localized_name("ja") == stage.name_ja
        assert stage.localized_effect("ja") == stage.effect_ja
        assert stage.localized_border("ja") == stage.border_ja
        assert stage.effect_id in EFFECT_NAMES
        assert stage.border_id in BORDER_NAMES
        assert stage.palette.card_bg != stage.palette.card_bg_alt
        assert stage.palette.window_bg != stage.palette.window_bg_alt
        for f in fields(stage.palette):
            val = getattr(stage.palette, f.name)
            assert HEX_RE.match(val), f"{stage.id}.{f.name}={val}"

    used_effects = {s.effect_id for s in DEFAULT_STAGES}
    assert len(EFFECT_NAMES) == 36
    assert used_effects == set(EFFECT_NAMES.keys())

    used_borders = {s.border_id for s in DEFAULT_STAGES}
    assert len(BORDER_NAMES) == 12
    assert used_borders == set(BORDER_NAMES.keys())

    by_id = {s.id: s for s in DEFAULT_STAGES}
    assert by_id["pastel_rose"].effect_id == "sakura"
    assert by_id["paper_meadow"].effect_id == "foliage"
    assert by_id["mist_azure"].effect_id == "rain"
    assert by_id["frost_cyan"].effect_id == "waterfall"
    assert by_id["dusk_amber"].effect_id == "sunset"
    assert by_id["obsidian_amber"].effect_id == "fire"
    assert by_id["neon_crimson"].effect_id == "explosion"
    assert by_id["terminal_emerald"].effect_id == "matrix"


def test_all_effect_and_border_renderers_step_and_paint_cleanly() -> None:
    _ensure_qapp()
    canvas = EffectCanvas(corner_radius=9)
    canvas.resize(220, 40)
    canvas.show()

    palette = DEFAULT_STAGES[0].palette
    borders = list(BORDER_NAMES.keys())
    for idx, kind in enumerate(EFFECT_NAMES):
        border_kind = borders[idx % len(borders)]
        canvas.set_effect(
            kind,
            palette,
            is_dark=(kind in ("fire", "explosion", "matrix", "starfield", "lava")),
            border_kind=border_kind,
            stage_progress=idx / max(1, len(EFFECT_NAMES) - 1),
        )
        canvas.trigger_click_pulse()
        canvas.trigger_stage_up_celebration("#2563EB", "#EC4899")
        assert canvas._wave_progress == 0.0
        canvas._step()
        assert canvas._wave_progress > 0.0
        pix = canvas.grab()
        assert not pix.isNull()

    canvas.close()


def test_visual_progression_scales_particles_and_anime_crowd() -> None:
    _ensure_qapp()
    sprites_dir = Path(__file__).resolve().parent.parent / "assets" / "anime"
    bank = AnimeSpriteBank(sprites_dir)

    canvas = EffectCanvas(corner_radius=9)
    canvas.resize(220, 40)
    canvas.set_sprite_bank(bank)
    canvas.show()

    canvas.set_effect("sakura", DEFAULT_STAGES[0].palette, False, "solid_clean", stage_progress=0.0)
    early_chibis = len(canvas._chibis)
    early_particles = canvas._target_count()

    canvas.set_effect("fireworks", DEFAULT_STAGES[-1].palette, True, "glow_neon", stage_progress=1.0)
    late_chibis = len(canvas._chibis)
    late_particles = canvas._target_count()

    assert early_chibis == 3
    assert late_chibis == 12
    assert late_particles > early_particles
    canvas.close()


def test_resolve_stage_transitions_across_500_thresholds() -> None:
    thresholds = default_thresholds()

    idx, stage, next_t = resolve_stage(0, thresholds)
    assert idx == 0
    assert stage.id == "paper_azure"
    assert next_t == 10

    idx, stage, next_t = resolve_stage(10, thresholds)
    assert idx == 1
    assert stage.id == "paper_sky"
    assert next_t == 20

    idx, stage, next_t = resolve_stage(thresholds[250], thresholds)
    assert idx == 250
    assert next_t == thresholds[251]

    idx, stage, next_t = resolve_stage(thresholds[-1] + 500, thresholds)
    assert idx == 499
    assert stage.id == "eclipse_graphite"
    assert next_t is None


def test_normalize_and_uniform_thresholds() -> None:
    assert normalize_thresholds(None) == default_thresholds()
    assert normalize_thresholds([0, 10, 20]) == default_thresholds()

    uniform = build_uniform_thresholds(10)
    assert len(uniform) == 500
    assert uniform[0] == 0
    assert uniform[499] == 4990

    bad = [5] * 500
    normalized = normalize_thresholds(bad)
    assert normalized[0] == 0
    assert all(normalized[i] > normalized[i - 1] for i in range(1, 500))


def test_color_and_palette_interpolation() -> None:
    assert interpolate_hex("#000000", "#FFFFFF", 0.0) == "#000000"
    assert interpolate_hex("#000000", "#FFFFFF", 1.0) == "#FFFFFF"
    assert interpolate_hex("#000000", "#FEFEFE", 0.5) == "#7F7F7F"

    p0 = DEFAULT_STAGES[0].palette
    p1 = DEFAULT_STAGES[499].palette
    mid = interpolate_palette(p0, p1, 0.5)
    assert mid.window_bg != p0.window_bg
    assert mid.window_bg != p1.window_bg


def test_state_store_roundtrip_language_and_day_rollover(tmp_path: Path) -> None:
    store = StateStore(tmp_path / "stats.json")
    state = AppState(
        today_date="2026-12-01",
        today_clicks=42,
        total_clicks=100,
        taskbar_right_offset=420,
        language="en",
    )
    state.record_click("left", current_day="2026-12-01")
    assert state.today_clicks == 43
    assert state.total_clicks == 101
    assert state.buttons.left == 1

    store.save(state)
    loaded = store.load()
    assert loaded.total_clicks == 101
    assert loaded.buttons.left == 1
    assert loaded.taskbar_right_offset == 420
    assert loaded.language == "en"
    assert loaded.today_clicks == 0


def test_click_rate_tracker_prunes_old_timestamps() -> None:
    tracker = ClickRateTracker(window_seconds=60.0)
    tracker.record(now=10.0)
    tracker.record(now=25.0)
    tracker.record(now=75.0)
    assert tracker.clicks_per_minute(now=75.0) == 2
    assert tracker.clicks_per_minute(now=200.0) == 0


def test_button_mapping() -> None:
    assert map_button_name(mouse.Button.left) == "left"
    assert map_button_name(mouse.Button.right) == "right"
    assert map_button_name(mouse.Button.middle) == "middle"


def test_anime_sprite_bank_loads_all_themed_packs() -> None:
    _ensure_qapp()
    sprites_dir = Path(__file__).resolve().parent.parent / "assets" / "anime"
    bank = AnimeSpriteBank(sprites_dir)
    assert bank.total_count == 45
    assert list(sprites_dir.glob("*_chibi_*.png")) == []
    for pack in ("fire", "water", "nature", "cyber", "cosmos"):
        assert len(bank.packs[pack]) >= 3
    assert len(bank.sprites_for_effect("sakura")) >= 4
    assert len(bank.sprites_for_effect("fire")) >= 10


def test_autostart_command_and_registry_toggle(tmp_path: Path) -> None:
    import winreg

    fake_python = tmp_path / "python.exe"
    fake_pythonw = tmp_path / "pythonw.exe"
    fake_python.write_text("")
    fake_pythonw.write_text("")
    script = tmp_path / "main.py"
    script.write_text("")

    cmd = build_startup_command(script, python_exe=fake_python)
    assert "pythonw.exe" in cmd.lower()
    assert str(script.resolve()) in cmd

    test_subkey = r"Software\ClickTrackerUnitTestRun"
    try:
        assert is_autostart_enabled("TestApp", subkey=test_subkey) is False
        assert set_autostart_enabled(True, script, "TestApp", subkey=test_subkey, python_exe=fake_python)
        assert is_autostart_enabled("TestApp", subkey=test_subkey) is True
        assert set_autostart_enabled(False, script, "TestApp", subkey=test_subkey)
        assert is_autostart_enabled("TestApp", subkey=test_subkey) is False
    finally:
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, test_subkey)
        except OSError:
            pass


def test_widget_bilingual_and_500_theme_switching(tmp_path: Path) -> None:
    _ensure_qapp()

    class StubMonitor(GlobalClickMonitor):
        def start(self) -> None:
            pass

        def stop(self) -> None:
            pass

    store = StateStore(tmp_path / "stats.json")
    state = AppState(
        thresholds=build_uniform_thresholds(5),
        stage_source="session",
        language="ru",
    )
    store.save(state)

    monitor = StubMonitor()
    widget = ClickWidgetWindow(store=store, monitor=monitor)
    widget.show()
    assert bool(widget.windowFlags() & Qt.WindowType.FramelessWindowHint)
    assert bool(widget.windowFlags() & Qt.WindowType.Tool)
    assert raise_above_taskbar(int(widget.winId())) is True
    assert widget.sprite_bank.total_count == 45
    assert len(widget.surface.effect_canvas._chibis) == 3
    assert not widget.surface.grab().isNull()

    tb = detect_taskbar_rect()
    assert tb.contains(widget.geometry().center())
    initial_pos = widget.pos()

    press = QMouseEvent(
        QEvent.Type.MouseButtonPress,
        QPointF(20, 20),
        QPointF(initial_pos.x() + 20, initial_pos.y() + 20),
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    move = QMouseEvent(
        QEvent.Type.MouseMove,
        QPointF(20, 20),
        QPointF(initial_pos.x() - 200, initial_pos.y() - 200),
        Qt.MouseButton.NoButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.mousePressEvent(press)
    widget.mouseMoveEvent(move)
    assert widget.pos() == initial_pos

    for _ in range(5):
        widget._on_click_detected("left")

    assert widget.session_clicks == 5
    assert widget._current_stage_idx == 1
    assert widget.theme_label.text() == DEFAULT_STAGES[1].name_ru
    assert widget.details_window.theme_badge.text() == f"Тема 2/500 • {DEFAULT_STAGES[1].name_ru}"

    # Switch language to English and Japanese and verify widget + details + settings
    widget.state.language = "en"
    widget._sync_ui(animate_theme=False)
    assert widget.theme_label.text() == DEFAULT_STAGES[1].name_en
    assert widget.details_window.theme_badge.text() == f"Theme 2/500 • {DEFAULT_STAGES[1].name_en}"
    assert widget.details_window.pause_btn.text() == "Pause"

    widget.state.language = "ja"
    widget._sync_ui(animate_theme=False)
    assert widget.theme_label.text() == DEFAULT_STAGES[1].name_ja
    assert widget.details_window.theme_badge.text() == f"テーマ 2/500 • {DEFAULT_STAGES[1].name_ja}"
    assert widget.details_window.pause_btn.text() == "いちじ停止"

    dlg = SettingsDialog(widget.state, DEFAULT_STAGES[0].palette, lambda: None, autostart_enabled=True)
    assert dlg.table.rowCount() == 500
    assert dlg.table.columnCount() == 4
    assert dlg.result_language() == "ja"
    assert dlg.save_btn.text() == "ほぞんする"
    assert dlg.result_show_anime() is True
    assert dlg.result_autostart() is True
    dlg.autostart_checkbox.setChecked(False)
    assert dlg.result_autostart() is False
    dlg.lang_combo.setCurrentIndex(0)  # switch back to Russian live
    assert dlg.result_language() == "ru"
    assert dlg.save_btn.text() == "Сохранить"
    dlg.close()

    widget.close()


def test_per_language_fonts_storage_and_settings(tmp_path: Path) -> None:
    _ensure_qapp()
    for lang_key in ("ru", "en", "ja"):
        families = available_fonts_for_language(lang_key)
        assert len(families) >= 1
        assert all(not f.startswith("@") for f in families)
        assert DEFAULT_FONTS[lang_key] in families

    assert ui_font_css("ja", {"ja": "MS PGothic"}).startswith('"MS PGothic"')

    store = StateStore(tmp_path / "font_stats.json")
    custom_fonts = {
        "ru": available_fonts_for_language("ru")[-1],
        "en": available_fonts_for_language("en")[-1],
        "ja": available_fonts_for_language("ja")[-1],
    }
    store.save(AppState(language="en", fonts=custom_fonts))
    reloaded = store.load()
    assert reloaded.fonts == custom_fonts

    dlg = SettingsDialog(reloaded, DEFAULT_STAGES[0].palette, lambda: None, autostart_enabled=False)
    assert dlg.result_fonts() == custom_fonts
    for lang_key in ("ru", "en", "ja"):
        assert dlg.font_combos[lang_key].currentData() == custom_fonts[lang_key]

    dlg.font_combos["en"].setCurrentIndex(0)
    assert dlg.result_fonts()["en"] == dlg.font_combos["en"].itemData(0)

    dlg._restore_default_fonts()
    assert dlg.result_fonts() == DEFAULT_FONTS
    dlg.close()

    class StubMonitor(GlobalClickMonitor):
        def start(self) -> None:
            pass

        def stop(self) -> None:
            pass

    widget = ClickWidgetWindow(store=store, monitor=StubMonitor())
    assert widget.counter_label.font().family() == custom_fonts["en"]
    assert widget.details_window.counter_label.font().family() == custom_fonts["en"]
    widget.close()


def test_single_instance_lock_and_throttled_updates(tmp_path: Path) -> None:
    from main import SingleInstanceLock

    lock1 = SingleInstanceLock("Local\\ClickTrackerTestUnitMutex")
    assert lock1.acquired is True
    lock2 = SingleInstanceLock("Local\\ClickTrackerTestUnitMutex")
    assert lock2.acquired is False
    lock1.release()

    lock3 = SingleInstanceLock("Local\\ClickTrackerTestUnitMutex")
    assert lock3.acquired is True
    lock3.release()

    _ensure_qapp()

    class StubMonitor(GlobalClickMonitor):
        def start(self) -> None:
            pass

        def stop(self) -> None:
            pass

    store = StateStore(tmp_path / "perf_stats.json")
    widget = ClickWidgetWindow(store=store, monitor=StubMonitor())
    widget.show()
    widget._on_click_detected("left")
    assert widget._tooltips_dirty is True
    widget._refresh_rate_and_day()
    assert widget._tooltips_dirty is False
    widget.close()


def test_achievements_gallery_custom_icons_positioning_dnd_and_backup(tmp_path: Path) -> None:
    import pytest
    from PySide6.QtGui import QImage
    from click_tracker.achievements import ACHIEVEMENTS, evaluate_achievements
    from click_tracker.anime_sprites import (
        delete_custom_icon,
        import_custom_circle_icon,
        list_custom_icons,
    )
    from click_tracker.dialogs import AchievementsDialog, CustomIconsDialog, ThemeGalleryDialog

    _ensure_qapp()

    # 1. Achievements evaluation
    state = AppState(
        total_clicks=1_050,
        today_clicks=1_050,
        thresholds=build_uniform_thresholds(10),
        stage_source="total",
    )
    state.buttons.right = 500
    newly = evaluate_achievements(
        state,
        session_clicks=550,
        current_cpm=150,
        stage_idx=105,
        unlock_date="2026-12-08",
    )
    unlocked_ids = {a.id for a in newly}
    assert {"first_click", "clicks_100", "clicks_1k", "session_500", "speed_120", "right_500", "stage_100"} <= unlocked_ids
    assert state.max_cpm == 150

    ach_dlg = AchievementsDialog(
        state=state,
        session_clicks=550,
        unlocked_stage_idx=105,
        palette=DEFAULT_STAGES[105].palette,
        is_dark=DEFAULT_STAGES[105].is_dark,
    )
    assert f"{len(state.unlocked_achievements)} из {len(ACHIEVEMENTS)}" in ach_dlg.summary_label.text()
    ach_dlg.close()

    # 2. Custom circular icon import / bank reload / delete
    sprites_dir = tmp_path / "anime"
    sprites_dir.mkdir()
    src_img = QImage(200, 120, QImage.Format.Format_ARGB32)
    src_img.fill(Qt.GlobalColor.cyan)
    src_file = tmp_path / "avatar.png"
    assert src_img.save(str(src_file), "PNG")

    imported_path = import_custom_circle_icon(src_file, sprites_dir)
    assert imported_path is not None and imported_path.exists()
    loaded = QImage(str(imported_path))
    assert loaded.width() == 128 and loaded.height() == 128
    assert loaded.pixelColor(0, 0).alpha() == 0  # circular transparent corners
    assert len(list_custom_icons(sprites_dir)) == 1

    bank = AnimeSpriteBank(sprites_dir)
    assert len(bank.packs["custom"]) == 1
    assert len(bank.sprites_for_effect("fire")) == 1

    icon_dlg = CustomIconsDialog(
        sprites_dir=sprites_dir,
        builtin_count=0,
        lang="ru",
        fonts=state.fonts,
        palette=DEFAULT_STAGES[0].palette,
        is_dark=False,
    )
    assert icon_dlg.list_widget.count() == 1
    icon_dlg.close()

    assert delete_custom_icon(imported_path, sprites_dir) is True
    assert list_custom_icons(sprites_dir) == []

    # 3. Theme gallery, pinning, positioning, game DND & backup import/export
    class StubMonitor(GlobalClickMonitor):
        def start(self) -> None:
            pass

        def stop(self) -> None:
            pass

    state.taskbar_anchor = "left"
    state.taskbar_right_offset = 40
    state.widget_width = 296
    state.widget_opacity = 85
    state.game_mode_dnd = True
    store = StateStore(tmp_path / "stats.json")
    backup_file = tmp_path / "backup.json"
    StateStore.export_to_file(backup_file, state)

    reloaded = StateStore.import_from_file(backup_file)
    assert reloaded.taskbar_anchor == "left"
    assert reloaded.widget_width == 296
    assert reloaded.widget_opacity == 85
    assert reloaded.game_mode_dnd is True
    assert reloaded.unlocked_achievements == state.unlocked_achievements

    bad_backup = tmp_path / "bad.json"
    bad_backup.write_text('{"foo": 123}', encoding="utf-8")
    with pytest.raises(ValueError):
        StateStore.import_from_file(bad_backup)

    store.save(reloaded)
    widget = ClickWidgetWindow(store=store, monitor=StubMonitor(), sprites_dir=sprites_dir)
    widget.show()
    tb = detect_taskbar_rect()
    pos = widget.compute_taskbar_position()
    assert widget.width() == 296
    assert pos.x() == max(tb.left() + 4, tb.left() + 40)

    gallery = ThemeGalleryDialog(
        state=widget.state,
        thresholds=widget._thresholds,
        unlocked_stage_idx=105,
        active_stage_idx=105,
        sprite_bank=widget.sprite_bank,
    )
    gallery.theme_selected.connect(widget._apply_pinned_theme)
    assert gallery.table.rowCount() == 500
    gallery.table.selectRow(12)
    assert gallery.apply_btn.isEnabled() is True
    gallery._apply_selected()
    assert widget.state.pinned_theme_id == DEFAULT_STAGES[12].id
    assert widget._current_stage_idx == 12

    gallery.table.selectRow(350)
    assert gallery.apply_btn.isEnabled() is False
    gallery._apply_auto()
    assert widget.state.pinned_theme_id is None
    assert widget._current_stage_idx == 105
    gallery.close()

    # Visual suspension during game DND pauses effect timer
    widget.surface.effect_canvas.set_visual_suspended(True)
    assert widget.surface.effect_canvas._timer.isActive() is False
    widget.surface.effect_canvas.set_visual_suspended(False)

    dlg = SettingsDialog(widget.state, DEFAULT_STAGES[0].palette, lambda: None, autostart_enabled=False)
    assert dlg.result_anchor() == "left"
    assert dlg.result_widget_width() == 296
    assert dlg.result_widget_opacity() == 85
    assert dlg.result_game_dnd() is True
    dlg.close()
    widget.close()


def test_combo_fever_and_compact_mini_badge(tmp_path: Path) -> None:
    from click_tracker.tracker import ComboTracker

    _ensure_qapp()

    # 1. Pure combo heat & Fever progression + decay
    combo = ComboTracker(grace_seconds=0.45, decay_per_second=0.40)
    s0 = combo.snapshot()
    assert s0.multiplier == 1 and s0.fever is False and s0.streak == 0

    for i in range(6):
        s = combo.record(1, now=10.0 + i * 0.05)
    assert s.multiplier == 2 and s.streak == 6

    for i in range(6):
        s = combo.record(1, now=10.35 + i * 0.05)
    assert s.multiplier == 3 and s.streak == 12

    for i in range(6):
        s = combo.record(1, now=10.70 + i * 0.05)
    assert s.multiplier == 4 and s.fever is True and s.streak == 18

    # Inside grace window stays hot, then cools down to x1
    assert combo.tick(now=11.10).fever is True
    cooled = combo.tick(now=15.00)
    assert cooled.heat == 0.0 and cooled.multiplier == 1 and cooled.streak == 0 and cooled.fever is False

    # 2. Widget compact mini-badge toggle & Fever visuals
    class StubMonitor(GlobalClickMonitor):
        def start(self) -> None:
            pass

        def stop(self) -> None:
            pass

    store = StateStore(tmp_path / "combo_stats.json")
    widget = ClickWidgetWindow(store=store, monitor=StubMonitor())
    widget.show()
    widget.details_window.show()
    full_w = widget.width()
    assert widget.state.compact_mode is False
    assert widget.compact_btn.text() == "‹"

    # Toggle into compact mini-badge in 1 click
    widget.compact_btn.click()
    assert widget.state.compact_mode is True
    assert widget.compact_btn.text() == "›"
    assert widget.width() < full_w
    assert widget.theme_label.isVisible() is False
    assert widget.pause_btn.isVisible() is False
    assert widget.expand_btn.isVisible() is False
    assert widget.progress_bar.isVisible() is False

    # Rapid clicks activate Fever badge + effect glow + details combo bar
    for _ in range(18):
        widget._on_click_detected("left")
    assert widget.combo_badge.isVisible() is True
    assert widget.combo_badge.text() == "🔥x4"
    assert widget.combo_badge.property("fever") is True
    assert widget.surface.effect_canvas._combo_fever is True
    assert widget.details_window.combo_bar.value() >= 80
    assert widget.details_window.combo_status_label.property("fever") is True

    # Persist compact_mode roundtrip
    store.save(widget.state)
    assert store.load().compact_mode is True

    # Expand back in 1 click
    widget.compact_btn.click()
    assert widget.state.compact_mode is False
    assert widget.width() == full_w
    assert widget.theme_label.isVisible() is True
    widget.close()


def test_daily_history_streak_chart_and_character_tuning(tmp_path: Path) -> None:
    from click_tracker.storage import average_daily_clicks, compute_streak, recent_daily_series

    _ensure_qapp()

    # 1. Daily history tracking across rollovers, streak & average
    state = AppState(today_date="2026-12-06")
    state.record_click("left", current_day="2026-12-06", count=100)
    state.record_click("left", current_day="2026-12-07", count=200)
    state.record_click("left", current_day="2026-12-08", count=300)
    assert state.daily_history == {
        "2026-12-06": 100,
        "2026-12-07": 200,
        "2026-12-08": 300,
    }
    assert compute_streak(state.daily_history, today_str="2026-12-08") == 3
    assert average_daily_clicks(state.daily_history, today_str="2026-12-08", days=7) == 200
    assert len(recent_daily_series(state.daily_history, today_str="2026-12-08", days=7)) == 7
    assert len(recent_daily_series(state.daily_history, today_str="2026-12-08", days=30)) == 30

    # Save and reload preserves daily_history and character tuning
    state.anime_pack_filter = "cyber"
    state.anime_scale = 140
    state.anime_density = 180
    state.anime_speed = 200
    store = StateStore(tmp_path / "hist_stats.json")
    store.save(state)
    reloaded = store.load()
    assert reloaded.daily_history == state.daily_history
    assert reloaded.anime_pack_filter == "cyber"
    assert reloaded.anime_scale == 140
    assert reloaded.anime_density == 180
    assert reloaded.anime_speed == 200

    # 2. DetailsWindow 7d/30d chart & Widget character filter/tuning
    class StubMonitor(GlobalClickMonitor):
        def start(self) -> None:
            pass

        def stop(self) -> None:
            pass

    widget = ClickWidgetWindow(store=store, monitor=StubMonitor())
    widget.show()
    widget._show_details_window()
    details = widget.details_window

    assert len(details._history_series) == 7
    assert details.history_range_btn.text() == "7 дн"
    details.history_range_btn.click()
    assert len(details._history_series) == 30
    assert details.history_range_btn.text() == "30 дн"

    # Character pack filter + custom_only filter + density scaling
    canvas = widget.surface.effect_canvas
    assert len(canvas._active_sprites()) == len(widget.sprite_bank.packs["cyber"])
    assert len(canvas._chibis) >= 4
    canvas.set_anime_settings("custom_only", 100, 100, 100)
    assert canvas._chibis == []
    canvas.set_anime_settings("fire", 120, 200, 150)
    assert len(canvas._active_sprites()) == len(widget.sprite_bank.packs["fire"])
    assert len(canvas._chibis) >= 5

    dlg = SettingsDialog(widget.state, DEFAULT_STAGES[0].palette, lambda: None, autostart_enabled=False)
    assert dlg.result_anime_pack() == "cyber"
    assert dlg.result_anime_scale() == 140
    assert dlg.result_anime_density() == 180
    assert dlg.result_anime_speed() == 200
    dlg.close()
    widget.close()


def test_per_app_top5_statistics_and_detection(tmp_path: Path) -> None:
    import time
    from click_tracker.storage import normalize_app_clicks, top_apps
    from click_tracker.ui import detect_active_app_name, friendly_app_name

    _ensure_qapp()

    assert friendly_app_name("chrome") == "Chrome"
    assert friendly_app_name("Code") == "VS Code"
    assert friendly_app_name("dota2") == "Dota 2"
    assert friendly_app_name("my_editor") == "My editor"

    state = AppState()
    state.record_click("left", count=150, app_name="Chrome")
    state.record_click("left", count=300, app_name="VS Code")
    state.record_click("left", count=90, app_name="Explorer")
    state.record_click("left", count=50, app_name="Telegram")
    state.record_click("left", count=210, app_name="CS2")
    state.record_click("left", count=10, app_name="Notepad")

    ranked = top_apps(state.app_clicks, limit=5)
    assert ranked == [
        ("VS Code", 300),
        ("CS2", 210),
        ("Chrome", 150),
        ("Explorer", 90),
        ("Telegram", 50),
    ]
    assert normalize_app_clicks({"Chrome": 10, "": 5, "bad": -2}) == {"Chrome": 10}

    store = StateStore(tmp_path / "apps_stats.json")
    store.save(state)
    reloaded = store.load()
    assert top_apps(reloaded.app_clicks, limit=5) == ranked

    class StubMonitor(GlobalClickMonitor):
        def start(self) -> None:
            pass

        def stop(self) -> None:
            pass

    widget = ClickWidgetWindow(store=store, monitor=StubMonitor())
    widget.show()
    widget._show_details_window()
    details = widget.details_window
    assert details.apps_empty_label.isVisible() is False
    visible_rows = [r for r in details.app_rows if r[0].isVisible()]
    assert len(visible_rows) == 5
    assert visible_rows[0][3].text() == "300"

    # Internal batch clicks without app_name should not alter Top-5 app stats
    widget._record_clicks(500, "left")
    assert top_apps(widget.state.app_clicks, limit=5) == ranked

    # Fast Win32 detection call must execute in sub-millisecond
    t0 = time.perf_counter()
    for _ in range(50):
        detect_active_app_name()
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert elapsed_ms < 50.0
    widget.close()
