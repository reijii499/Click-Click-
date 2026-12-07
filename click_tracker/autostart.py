"""Windows HKCU Run registry autostart management."""

from __future__ import annotations

from pathlib import Path
import sys

try:
    import winreg
except ImportError:  # pragma: no cover - non-Windows fallback
    winreg = None  # type: ignore[assignment]

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "ClickTrackerWidget"


def build_startup_command(script_path: Path, python_exe: Path | None = None) -> str:
    """Build a silent pythonw.exe startup command for main.py."""
    exe = Path(python_exe) if python_exe is not None else Path(sys.executable)
    if exe.name.lower() == "python.exe":
        pythonw = exe.with_name("pythonw.exe")
        if pythonw.exists():
            exe = pythonw
    return f'"{exe}" "{Path(script_path).resolve()}"'


def is_autostart_enabled(
    app_name: str = APP_REG_NAME,
    subkey: str = RUN_KEY_PATH,
) -> bool:
    """Return True if the startup registry value exists."""
    if sys.platform != "win32" or winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, app_name)
            return bool(str(value).strip())
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_autostart_enabled(
    enabled: bool,
    script_path: Path,
    app_name: str = APP_REG_NAME,
    subkey: str = RUN_KEY_PATH,
    python_exe: Path | None = None,
) -> bool:
    """Enable or disable automatic launch on Windows sign-in."""
    if sys.platform != "win32" or winreg is None:
        return False
    try:
        if enabled:
            cmd = build_startup_command(script_path, python_exe=python_exe)
            with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, cmd)
            return True

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_SET_VALUE
        ) as key:
            try:
                winreg.DeleteValue(key, app_name)
            except FileNotFoundError:
                pass
        return True
    except OSError:
        return False
