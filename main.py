"""Entry point for the Click Tracker floating desktop widget."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from pathlib import Path
import sys

from PySide6.QtWidgets import QApplication

from click_tracker.storage import StateStore
from click_tracker.tracker import GlobalClickMonitor
from click_tracker.ui import ClickWidgetWindow


class SingleInstanceLock:
    """Prevent duplicate background hooks/widgets via a Windows named mutex."""

    def __init__(self, name: str = "Local\\ClickTrackerDesktopWidgetMutex") -> None:
        self._name = name
        self._handle: int | None = None
        self.acquired = self._acquire()

    def _acquire(self) -> bool:
        if sys.platform != "win32":
            return True
        kernel32 = ctypes.windll.kernel32
        kernel32.CreateMutexW.argtypes = [
            ctypes.c_void_p,
            wintypes.BOOL,
            wintypes.LPCWSTR,
        ]
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.GetLastError.argtypes = []
        kernel32.GetLastError.restype = wintypes.DWORD
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL

        handle = kernel32.CreateMutexW(None, False, self._name)
        if not handle:
            return True
        ERROR_ALREADY_EXISTS = 183
        if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
            kernel32.CloseHandle(handle)
            return False
        self._handle = int(handle)
        return True

    def release(self) -> None:
        if sys.platform == "win32" and self._handle:
            ctypes.windll.kernel32.CloseHandle(wintypes.HANDLE(self._handle))
            self._handle = None


def main() -> int:
    lock = SingleInstanceLock()
    if not lock.acquired:
        return 0

    try:
        app = QApplication(sys.argv)
        app.setApplicationName("Счётчик кликов")
        app.setQuitOnLastWindowClosed(False)

        base_dir = Path(__file__).resolve().parent
        store = StateStore(base_dir / "data" / "stats.json")
        monitor = GlobalClickMonitor()

        widget = ClickWidgetWindow(store=store, monitor=monitor)
        widget.show()
        return app.exec()
    finally:
        lock.release()


if __name__ == "__main__":
    raise SystemExit(main())
