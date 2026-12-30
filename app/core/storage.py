"""Persistenz: Einstellungen, Profile und Makros unter %APPDATA% + Autostart (Registry)."""
from __future__ import annotations

import json
import os
import re
import sys
from typing import Optional

APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "AutomaticKeyboardPresser")
SETTINGS_FILE = os.path.join(APP_DIR, "settings.json")
PROFILES_DIR = os.path.join(APP_DIR, "profiles")
MACROS_DIR = os.path.join(APP_DIR, "macros")

DEFAULT_SETTINGS: dict = {
    "hotkey_start_stop": "f6",   # alle Tasten-Jobs an/aus
    "hotkey_mouse": "f7",        # Maus-Clicker an/aus
    "hotkey_panic": "f8",        # alles sofort stoppen
    "always_on_top": False,
    "minimize_to_tray": True,
    "start_minimized": False,
    "autostart": False,
}


def _ensure_dirs() -> None:
    for d in (APP_DIR, PROFILES_DIR, MACROS_DIR):
        os.makedirs(d, exist_ok=True)


def _safe_name(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip().strip(".")
    return name[:80] or "unbenannt"


def load_settings() -> dict:
    _ensure_dirs()
    settings = dict(DEFAULT_SETTINGS)
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            settings.update(data)
    except Exception:
        pass
    return settings


def save_settings(settings: dict) -> None:
    _ensure_dirs()
    with open(SETTINGS_FILE, "w", encoding="utf-8") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)


def _list_json(directory: str) -> list[str]:
    _ensure_dirs()
    try:
        return sorted(f[:-5] for f in os.listdir(directory) if f.endswith(".json"))
    except Exception:
        return []


def _load_json(directory: str, name: str) -> Optional[object]:
    path = os.path.join(directory, _safe_name(name) + ".json")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def _save_json(directory: str, name: str, data) -> None:
    _ensure_dirs()
    path = os.path.join(directory, _safe_name(name) + ".json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)


def _delete_json(directory: str, name: str) -> None:
    path = os.path.join(directory, _safe_name(name) + ".json")
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


# ---- Profile ----
def save_profile(name: str, data: dict) -> None:
    _save_json(PROFILES_DIR, name, data)


def list_profiles() -> list[str]:
    return _list_json(PROFILES_DIR)


def load_profile(name: str) -> Optional[dict]:
    data = _load_json(PROFILES_DIR, name)
    return data if isinstance(data, dict) else None


def delete_profile(name: str) -> None:
    _delete_json(PROFILES_DIR, name)


# ---- Makros ----
def save_macro(name: str, events: list) -> None:
    _save_json(MACROS_DIR, name, {"events": events})


def list_macros() -> list[str]:
    return _list_json(MACROS_DIR)


def load_macro(name: str) -> Optional[list]:
    data = _load_json(MACROS_DIR, name)
    if isinstance(data, dict) and isinstance(data.get("events"), list):
        return data["events"]
    return None


def delete_macro(name: str) -> None:
    _delete_json(MACROS_DIR, name)


# ---- Autostart ----
def set_autostart(enabled: bool, exe_path: Optional[str] = None) -> None:
    """ traegt die App in HKCU\\...\\Run ein bzw. entfernt sie wieder """
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            path = exe_path or (sys.executable if getattr(sys, "frozen", False) else sys.argv[0])
            winreg.SetValueEx(key, "AutomaticKeyboardPresser", 0, winreg.REG_SZ, f'"{path}" --minimized')
        else:
            try:
                winreg.DeleteValue(key, "AutomaticKeyboardPresser")
            except FileNotFoundError:
                pass
