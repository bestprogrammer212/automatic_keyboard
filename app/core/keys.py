"""Tastatur-Mapping: interne Namen <-> pynput-Tasten, deutsche Anzeigenamen, Tastenerfassung."""
from __future__ import annotations

import threading
from typing import Optional

from pynput import keyboard
from pynput.keyboard import Key, KeyCode

# Interne Namen fuer Sondertasten
_SPECIAL: dict[str, Key] = {
    "space": Key.space,
    "enter": Key.enter,
    "tab": Key.tab,
    "esc": Key.esc,
    "backspace": Key.backspace,
    "delete": Key.delete,
    "insert": Key.insert,
    "home": Key.home,
    "end": Key.end,
    "page_up": Key.page_up,
    "page_down": Key.page_down,
    "up": Key.up,
    "down": Key.down,
    "left": Key.left,
    "right": Key.right,
    "shift": Key.shift,
    "shift_l": Key.shift_l,
    "shift_r": Key.shift_r,
    "ctrl": Key.ctrl,
    "ctrl_l": Key.ctrl_l,
    "ctrl_r": Key.ctrl_r,
    "alt": Key.alt,
    "alt_l": Key.alt_l,
    "alt_r": Key.alt_r,
    "alt_gr": Key.alt_gr,
    "win": Key.cmd,
    "win_l": Key.cmd_l,
    "win_r": Key.cmd_r,
    "caps_lock": Key.caps_lock,
    "num_lock": Key.num_lock,
    "scroll_lock": Key.scroll_lock,
    "print_screen": Key.print_screen,
    "pause": Key.pause,
    "menu": Key.menu,
    "media_play_pause": Key.media_play_pause,
    "media_stop": Key.media_stop,
    "media_previous": Key.media_previous,
    "media_next": Key.media_next,
    "volume_up": Key.media_volume_up,
    "volume_down": Key.media_volume_down,
    "volume_mute": Key.media_volume_mute,
}
for _i in range(1, 25):
    _SPECIAL[f"f{_i}"] = getattr(Key, f"f{_i}")

KEY_MAP: dict[str, object] = dict(_SPECIAL)
for _c in "abcdefghijklmnopqrstuvwxyz0123456789":
    KEY_MAP[_c] = KeyCode.from_char(_c)
for _d in range(10):
    KEY_MAP[f"num_{_d}"] = KeyCode.from_vk(0x60 + _d)
KEY_MAP.update({
    "num_add": KeyCode.from_vk(0x6B),
    "num_subtract": KeyCode.from_vk(0x6D),
    "num_multiply": KeyCode.from_vk(0x6A),
    "num_divide": KeyCode.from_vk(0x6F),
    "num_decimal": KeyCode.from_vk(0x6E),
})

# Deutsche Anzeigenamen fuer die UI
GERMAN_LABELS: dict[str, str] = {
    "space": "Leertaste", "enter": "Enter", "tab": "Tab", "esc": "Esc",
    "backspace": "Rücktaste", "delete": "Entf", "insert": "Einfg",
    "home": "Pos1", "end": "Ende", "page_up": "Bild ↑", "page_down": "Bild ↓",
    "up": "Pfeil ↑", "down": "Pfeil ↓", "left": "Pfeil ←", "right": "Pfeil →",
    "shift": "Shift", "shift_l": "Shift links", "shift_r": "Shift rechts",
    "ctrl": "Strg", "ctrl_l": "Strg links", "ctrl_r": "Strg rechts",
    "alt": "Alt", "alt_l": "Alt links", "alt_r": "Alt rechts", "alt_gr": "Alt Gr",
    "win": "Windows-Taste", "win_l": "Win links", "win_r": "Win rechts",
    "caps_lock": "Feststelltaste", "num_lock": "Num-Fest", "scroll_lock": "Rollen-Fest",
    "print_screen": "Druck", "pause": "Pause", "menu": "Kontextmenü",
    "media_play_pause": "Play/Pause", "media_stop": "Stopp",
    "media_previous": "Zurück", "media_next": "Weiter",
    "volume_up": "Lauter", "volume_down": "Leiser", "volume_mute": "Stumm",
}


def _sort_key(name: str):
    if len(name) == 1:
        return (0, name)
    if name.startswith("f") and name[1:].isdigit():
        return (1, int(name[1:]))
    if name.startswith("num_"):
        return (2, name)
    return (3, name)


# Alle waehlbaren Tasten fuer die ComboBox
KEY_NAMES: list[str] = sorted(KEY_MAP.keys(), key=_sort_key)


def display_label(name: str) -> str:
    """ schoener Anzeigename fuer die UI """
    if name in GERMAN_LABELS:
        return GERMAN_LABELS[name]
    if len(name) == 1:
        return name.upper()
    return name.replace("_", " ").upper()


def resolve_key(name: str):
    """ internen Namen in ein pynput-Key/KeyCode umwandeln """
    if name in KEY_MAP:
        return KEY_MAP[name]
    if name.startswith("vk_"):
        return KeyCode.from_vk(int(name[3:]))
    if len(name) == 1:
        return KeyCode.from_char(name)
    raise KeyError(f"Unbekannte Taste: {name}")


def key_to_name(key) -> Optional[str]:
    """ eine von pynput gemeldete Taste in einen internen Namen umwandeln """
    if isinstance(key, Key):
        for name, k in _SPECIAL.items():
            if k is key:
                return name
        return None
    if isinstance(key, KeyCode):
        ch = getattr(key, "char", None)
        if ch and len(ch) == 1 and ch.isalnum():
            return ch.lower()
        vk = getattr(key, "vk", None)
        if vk is not None:
            if 0x60 <= vk <= 0x69:
                return f"num_{vk - 0x60}"
            return f"vk_{vk}"
    return None


def hotkey_format(name: str) -> str:
    """ internen Namen in pynput-GlobalHotKeys-Format bringen, z. B. '<f6>' """
    return f"<{name}>"


def capture_key(timeout: float = 8.0) -> Optional[str]:
    """ naechste gedrueckte Taste erfassen (blockiert bis zu `timeout` Sekunden) """
    result: dict = {}

    def on_press(key):
        result["name"] = key_to_name(key)
        return False  # Listener stoppen

    with keyboard.Listener(on_press=on_press) as listener:
        listener.join(timeout)
    return result.get("name")
