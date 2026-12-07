"""Persistent settings and click statistics storage."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
import json
from pathlib import Path
from typing import Literal

from .themes import default_thresholds, normalize_thresholds

StageSource = Literal["session", "today", "total"]
LanguageCode = Literal["ru", "en", "ja"]
TaskbarAnchor = Literal["right", "left"]
VALID_SOURCES: tuple[StageSource, ...] = ("session", "today", "total")
VALID_LANGUAGES: tuple[LanguageCode, ...] = ("ru", "en", "ja")
VALID_ANCHORS: tuple[TaskbarAnchor, ...] = ("right", "left")
VALID_ANIME_FILTERS: tuple[str, ...] = (
    "all",
    "fire",
    "water",
    "nature",
    "cyber",
    "cosmos",
    "custom_only",
)


def normalize_daily_history(raw: object) -> dict[str, int]:
    """Validate YYYY-MM-DD -> non-negative click count mapping."""
    cleaned: dict[str, int] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if not isinstance(k, str):
                continue
            try:
                date.fromisoformat(k)
                cnt = max(0, int(v))
            except (ValueError, TypeError):
                continue
            if cnt > 0:
                cleaned[k] = cnt
    return dict(sorted(cleaned.items()))


def normalize_app_clicks(raw: object) -> dict[str, int]:
    """Validate app display name -> click count mapping, keeping top 200 sorted descending."""
    cleaned: dict[str, int] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if not isinstance(k, str):
                continue
            name = k.strip()[:64]
            if not name:
                continue
            try:
                cnt = max(0, int(v))
            except (ValueError, TypeError):
                continue
            if cnt > 0:
                cleaned[name] = cleaned.get(name, 0) + cnt
    ordered = sorted(cleaned.items(), key=lambda kv: (-kv[1], kv[0].lower()))[:200]
    return dict(ordered)


def top_apps(app_clicks: dict[str, int], limit: int = 5) -> list[tuple[str, int]]:
    """Return top-N programs sorted by click count descending."""
    items = [(k, max(0, int(v))) for k, v in app_clicks.items() if k.strip() and int(v) > 0]
    items.sort(key=lambda kv: (-kv[1], kv[0].lower()))
    return items[: max(1, int(limit))]


def recent_daily_series(
    daily_history: dict[str, int],
    today_str: str | None = None,
    days: int = 7,
) -> list[tuple[str, int]]:
    """Return chronological (YYYY-MM-DD, clicks) pairs for the last ``days`` days."""
    count = max(1, int(days))
    try:
        end_day = date.fromisoformat(today_str) if today_str else date.today()
    except ValueError:
        end_day = date.today()
    start_day = end_day - timedelta(days=count - 1)
    result: list[tuple[str, int]] = []
    for offset in range(count):
        d = (start_day + timedelta(days=offset)).isoformat()
        result.append((d, max(0, int(daily_history.get(d, 0)))))
    return result


def compute_streak(
    daily_history: dict[str, int],
    today_str: str | None = None,
) -> int:
    """Count consecutive active days (>0 clicks) ending today or yesterday."""
    try:
        today = date.fromisoformat(today_str) if today_str else date.today()
    except ValueError:
        today = date.today()
    anchor = today
    if daily_history.get(anchor.isoformat(), 0) <= 0:
        anchor = today - timedelta(days=1)
        if daily_history.get(anchor.isoformat(), 0) <= 0:
            return 0
    streak = 0
    cur = anchor
    while daily_history.get(cur.isoformat(), 0) > 0:
        streak += 1
        cur -= timedelta(days=1)
    return streak


def average_daily_clicks(
    daily_history: dict[str, int],
    today_str: str | None = None,
    days: int = 30,
) -> int:
    """Return rounded average clicks per active day across the recent window."""
    series = recent_daily_series(daily_history, today_str=today_str, days=days)
    active_vals = [cnt for _day, cnt in series if cnt > 0]
    if not active_vals:
        return 0
    return int(round(sum(active_vals) / len(active_vals)))
DEFAULT_FONTS: dict[LanguageCode, str] = {
    "ru": "Segoe UI",
    "en": "Segoe UI",
    "ja": "Yu Gothic UI",
}


def normalize_fonts(raw: object) -> dict[str, str]:
    """Normalize per-language font mapping with safe defaults."""
    fonts: dict[str, str] = dict(DEFAULT_FONTS)
    if isinstance(raw, dict):
        for lang in VALID_LANGUAGES:
            val = raw.get(lang)
            if isinstance(val, str) and val.strip():
                fonts[lang] = val.strip()
    return fonts


def _today_str() -> str:
    return date.today().isoformat()


@dataclass
class ButtonCounts:
    """Breakdown of mouse clicks by button."""

    left: int = 0
    right: int = 0
    middle: int = 0
    other: int = 0

    def increment(self, button_name: str, count: int = 1) -> None:
        if count <= 0:
            return
        if button_name in ("left", "right", "middle"):
            setattr(self, button_name, getattr(self, button_name) + count)
        else:
            self.other += count


@dataclass
class AppState:
    """Persisted statistics and user configuration."""

    total_clicks: int = 0
    today_date: str = field(default_factory=_today_str)
    today_clicks: int = 0
    buttons: ButtonCounts = field(default_factory=ButtonCounts)
    thresholds: list[int] = field(default_factory=default_thresholds)
    stage_source: StageSource = "today"
    always_on_top: bool = True
    minimize_to_tray: bool = False
    taskbar_right_offset: int = 420
    taskbar_anchor: TaskbarAnchor = "right"
    widget_width: int = 248
    widget_opacity: int = 100
    compact_mode: bool = False
    language: LanguageCode = "ru"
    show_anime_characters: bool = True
    anime_pack_filter: str = "all"
    anime_scale: int = 100
    anime_density: int = 100
    anime_speed: int = 100
    game_mode_dnd: bool = True
    pinned_theme_id: str | None = None
    unlocked_achievements: dict[str, str] = field(default_factory=dict)
    daily_history: dict[str, int] = field(default_factory=dict)
    app_clicks: dict[str, int] = field(default_factory=dict)
    max_cpm: int = 0
    best_today_clicks: int = 0
    best_session_clicks: int = 0
    max_stage_reached: int = 0
    fonts: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_FONTS))

    def roll_day_if_needed(self, current_day: str | None = None) -> bool:
        """Reset today's counter when the calendar date changes."""
        day = current_day or _today_str()
        if self.today_date != day:
            if self.today_clicks > 0:
                self.daily_history[self.today_date] = max(
                    self.daily_history.get(self.today_date, 0),
                    self.today_clicks,
                )
            self.today_date = day
            self.today_clicks = 0
            return True
        return False

    def record_click(
        self,
        button_name: str,
        current_day: str | None = None,
        count: int = 1,
        app_name: str | None = None,
    ) -> None:
        """Record one or more mouse clicks and update counters."""
        if count <= 0:
            return
        self.roll_day_if_needed(current_day)
        self.total_clicks += count
        self.today_clicks += count
        self.daily_history[self.today_date] = self.today_clicks
        self.buttons.increment(button_name, count=count)
        if isinstance(app_name, str) and app_name.strip():
            key = app_name.strip()[:64]
            self.app_clicks[key] = self.app_clicks.get(key, 0) + count

    def reset_all_stats(self) -> None:
        """Reset all persisted click counters while preserving settings."""
        self.total_clicks = 0
        self.today_date = _today_str()
        self.today_clicks = 0
        self.buttons = ButtonCounts()
        self.pinned_theme_id = None
        self.unlocked_achievements = {}
        self.daily_history = {}
        self.app_clicks = {}
        self.max_cpm = 0
        self.best_today_clicks = 0
        self.best_session_clicks = 0
        self.max_stage_reached = 0

    def to_dict(self) -> dict:
        data = asdict(self)
        data["thresholds"] = normalize_thresholds(self.thresholds)
        data["fonts"] = normalize_fonts(self.fonts)
        data["daily_history"] = normalize_daily_history(self.daily_history)
        data["app_clicks"] = normalize_app_clicks(self.app_clicks)
        return data

    @classmethod
    def from_dict(cls, raw: dict) -> AppState:
        raw_buttons = raw.get("buttons")
        buttons = ButtonCounts()
        if isinstance(raw_buttons, dict):
            buttons = ButtonCounts(
                left=max(0, int(raw_buttons.get("left", 0))),
                right=max(0, int(raw_buttons.get("right", 0))),
                middle=max(0, int(raw_buttons.get("middle", 0))),
                other=max(0, int(raw_buttons.get("other", 0))),
            )

        raw_source = raw.get("stage_source", "today")
        stage_source: StageSource = (
            raw_source if raw_source in VALID_SOURCES else "today"
        )

        raw_offset = raw.get("taskbar_right_offset", 420)
        taskbar_right_offset = (
            max(0, min(3000, int(raw_offset)))
            if isinstance(raw_offset, (int, float))
            else 420
        )

        raw_lang = raw.get("language", "ru")
        language: LanguageCode = raw_lang if raw_lang in VALID_LANGUAGES else "ru"

        raw_anchor = raw.get("taskbar_anchor", "right")
        taskbar_anchor: TaskbarAnchor = (
            raw_anchor if raw_anchor in VALID_ANCHORS else "right"
        )

        raw_width = raw.get("widget_width", 248)
        widget_width = (
            max(200, min(380, int(raw_width)))
            if isinstance(raw_width, (int, float))
            else 248
        )

        raw_opacity = raw.get("widget_opacity", 100)
        widget_opacity = (
            max(50, min(100, int(raw_opacity)))
            if isinstance(raw_opacity, (int, float))
            else 100
        )

        raw_pinned = raw.get("pinned_theme_id")
        pinned_theme_id = (
            str(raw_pinned).strip() if isinstance(raw_pinned, str) and raw_pinned.strip() else None
        )

        raw_ach = raw.get("unlocked_achievements")
        unlocked_achievements: dict[str, str] = {}
        if isinstance(raw_ach, dict):
            for k, v in raw_ach.items():
                if isinstance(k, str) and k.strip():
                    unlocked_achievements[k.strip()] = str(v) if v is not None else _today_str()

        today_date = str(raw.get("today_date") or _today_str())
        today_clicks = max(0, int(raw.get("today_clicks", 0)))
        daily_history = normalize_daily_history(raw.get("daily_history"))
        if today_clicks > 0:
            daily_history[today_date] = max(daily_history.get(today_date, 0), today_clicks)

        raw_pack = raw.get("anime_pack_filter", "all")
        anime_pack_filter = raw_pack if raw_pack in VALID_ANIME_FILTERS else "all"

        def _clamp_int(val: object, lo: int, hi: int, default: int) -> int:
            return max(lo, min(hi, int(val))) if isinstance(val, (int, float)) else default

        state = cls(
            total_clicks=max(0, int(raw.get("total_clicks", 0))),
            today_date=today_date,
            today_clicks=today_clicks,
            buttons=buttons,
            thresholds=normalize_thresholds(raw.get("thresholds")),
            stage_source=stage_source,
            always_on_top=bool(raw.get("always_on_top", True)),
            minimize_to_tray=bool(raw.get("minimize_to_tray", False)),
            taskbar_right_offset=taskbar_right_offset,
            taskbar_anchor=taskbar_anchor,
            widget_width=widget_width,
            widget_opacity=widget_opacity,
            compact_mode=bool(raw.get("compact_mode", False)),
            language=language,
            show_anime_characters=bool(raw.get("show_anime_characters", True)),
            anime_pack_filter=anime_pack_filter,
            anime_scale=_clamp_int(raw.get("anime_scale", 100), 60, 160, 100),
            anime_density=_clamp_int(raw.get("anime_density", 100), 40, 200, 100),
            anime_speed=_clamp_int(raw.get("anime_speed", 100), 30, 250, 100),
            game_mode_dnd=bool(raw.get("game_mode_dnd", True)),
            pinned_theme_id=pinned_theme_id,
            unlocked_achievements=unlocked_achievements,
            daily_history=daily_history,
            app_clicks=normalize_app_clicks(raw.get("app_clicks")),
            max_cpm=max(0, int(raw.get("max_cpm", 0))),
            best_today_clicks=max(0, int(raw.get("best_today_clicks", 0))),
            best_session_clicks=max(0, int(raw.get("best_session_clicks", 0))),
            max_stage_reached=max(0, min(499, int(raw.get("max_stage_reached", 0)))),
            fonts=normalize_fonts(raw.get("fonts")),
        )
        state.roll_day_if_needed()
        return state


class StateStore:
    """JSON file persistence for AppState."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def load(self) -> AppState:
        """Load state from disk, returning defaults if missing or invalid."""
        if not self.path.exists():
            return AppState()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return AppState.from_dict(raw)
        except (OSError, ValueError, TypeError):
            pass
        return AppState()

    def save(self, state: AppState) -> None:
        """Atomically write state to disk."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.path.with_suffix(".tmp")
        payload = json.dumps(state.to_dict(), ensure_ascii=False, indent=2)
        temp_path.write_text(payload, encoding="utf-8")
        temp_path.replace(self.path)

    @staticmethod
    def export_to_file(dest_path: Path, state: AppState) -> None:
        """Write an AppState JSON backup to any user-chosen path."""
        target = Path(dest_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(state.to_dict(), ensure_ascii=False, indent=2)
        target.write_text(payload, encoding="utf-8")

    @staticmethod
    def import_from_file(src_path: Path) -> AppState:
        """Load and validate an AppState JSON backup file."""
        raw = json.loads(Path(src_path).read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("Invalid backup format: root must be a JSON object.")
        recognizable = {
            "total_clicks",
            "today_clicks",
            "thresholds",
            "buttons",
            "unlocked_achievements",
        }
        if not any(key in raw for key in recognizable):
            raise ValueError("Invalid backup format: missing click tracker data.")
        return AppState.from_dict(raw)
