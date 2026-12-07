"""Global mouse click tracker using pynput with Qt signal bridging."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import time

from PySide6.QtCore import QObject, Signal
from pynput import mouse


def map_button_name(button: mouse.Button) -> str:
    """Normalize pynput mouse button into a short key."""
    if button == mouse.Button.left:
        return "left"
    if button == mouse.Button.right:
        return "right"
    if button == mouse.Button.middle:
        return "middle"
    return "other"


class ClickRateTracker:
    """Computes rolling clicks-per-minute over a 60-second window."""

    def __init__(self, window_seconds: float = 60.0) -> None:
        self.window_seconds = window_seconds
        self._timestamps: deque[float] = deque()

    def record(self, now: float | None = None, count: int = 1) -> None:
        if count <= 0:
            return
        ts = now if now is not None else time.monotonic()
        self._timestamps.extend([ts] * count)
        self._prune(ts)

    def clicks_per_minute(self, now: float | None = None) -> int:
        ts = now if now is not None else time.monotonic()
        self._prune(ts)
        return len(self._timestamps)

    def reset(self) -> None:
        self._timestamps.clear()

    def _prune(self, now: float) -> None:
        cutoff = now - self.window_seconds
        while self._timestamps and self._timestamps[0] < cutoff:
            self._timestamps.popleft()


@dataclass(frozen=True)
class ComboSnapshot:
    """Current click heat, multiplier tier, streak, and Fever state."""

    heat: float
    multiplier: int
    streak: int
    fever: bool


class ComboTracker:
    """Tracks click heat bar, multiplier (x1..x4), and Fever bursts."""

    def __init__(
        self,
        grace_seconds: float = 0.45,
        decay_per_second: float = 0.36,
    ) -> None:
        self.grace_seconds = grace_seconds
        self.decay_per_second = decay_per_second
        self.heat = 0.0
        self.streak = 0
        self._last_click_ts = 0.0
        self._last_tick_ts = 0.0

    def _decay_to(self, ts: float) -> None:
        if self._last_tick_ts <= 0.0:
            self._last_tick_ts = ts
            return
        dt = max(0.0, ts - self._last_tick_ts)
        self._last_tick_ts = ts
        if ts - self._last_click_ts <= self.grace_seconds:
            return
        # Grace period may have ended partway through this interval
        active_decay_dt = min(dt, ts - (self._last_click_ts + self.grace_seconds))
        if active_decay_dt > 0.0:
            self.heat = max(0.0, self.heat - active_decay_dt * self.decay_per_second)
            if self.heat == 0.0:
                self.streak = 0

    def record(self, count: int = 1, now: float | None = None) -> ComboSnapshot:
        if count <= 0:
            return self.snapshot(now)
        ts = now if now is not None else time.monotonic()
        self._decay_to(ts)
        if self.heat <= 0.0:
            self.streak = count
        else:
            self.streak += count
        self.heat = min(1.0, self.heat + 0.055 * min(count, 16))
        self._last_click_ts = ts
        self._last_tick_ts = ts
        return self.snapshot(ts)

    def tick(self, now: float | None = None) -> ComboSnapshot:
        ts = now if now is not None else time.monotonic()
        self._decay_to(ts)
        return self.snapshot(ts)

    def reset(self) -> None:
        self.heat = 0.0
        self.streak = 0
        self._last_click_ts = 0.0
        self._last_tick_ts = 0.0

    def snapshot(self, _now: float | None = None) -> ComboSnapshot:
        if self.heat >= 0.80:
            mult, fever = 4, True
        elif self.heat >= 0.52:
            mult, fever = 3, False
        elif self.heat >= 0.25:
            mult, fever = 2, False
        else:
            mult, fever = 1, False
        return ComboSnapshot(
            heat=round(self.heat, 4),
            multiplier=mult,
            streak=self.streak,
            fever=fever,
        )


class GlobalClickMonitor(QObject):
    """Listens for system-wide mouse clicks on a background hook thread."""

    click_detected = Signal(str)
    mouse_activity = Signal()
    listener_error = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._listener: mouse.Listener | None = None
        self._paused = False

    @property
    def is_paused(self) -> bool:
        return self._paused

    @property
    def is_running(self) -> bool:
        return self._listener is not None and self._listener.is_alive()

    def set_paused(self, paused: bool) -> None:
        self._paused = paused

    def start(self) -> None:
        if self._listener is not None:
            return
        try:
            self._listener = mouse.Listener(on_click=self._handle_click)
            self._listener.start()
        except Exception as exc:  # pragma: no cover - OS hook failure fallback
            self._listener = None
            self.listener_error.emit(str(exc))

    def stop(self) -> None:
        listener = self._listener
        self._listener = None
        if listener is not None:
            listener.stop()
            listener.join(timeout=1.0)

    def _handle_click(
        self, _x: int, _y: int, button: mouse.Button, pressed: bool
    ) -> None:
        if not pressed:
            return
        self.mouse_activity.emit()
        if self._paused:
            return
        self.click_detected.emit(map_button_name(button))
