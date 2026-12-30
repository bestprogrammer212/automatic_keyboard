"""Automatisierungs-Engine: Key-Presser, Maus-Clicker, Scroll, Makro-Rekorder/Player, globale Hotkeys."""
from __future__ import annotations

import random
import threading
import time
from typing import Callable, Optional

from pynput import keyboard, mouse
from pynput.keyboard import Controller as KbdController
from pynput.mouse import Button, Controller as MouseController

from .keys import key_to_name, resolve_key

_BUTTONS = {"left": Button.left, "right": Button.right, "middle": Button.middle}


def _jittered_sleep(seconds: float, jitter_pct: float) -> None:
    """ schlaeft `seconds` +/- jitter_pct Prozent """
    if seconds <= 0:
        return
    j = seconds * (jitter_pct / 100.0)
    time.sleep(max(0.001, seconds + random.uniform(-j, j)))


class _LoopJob:
    """ Basisklasse fuer wiederholende Jobs in einem Daemon-Thread """

    def __init__(self, interval_ms: int, jitter_pct: float) -> None:
        self.interval_ms = max(1, int(interval_ms))
        self.jitter_pct = max(0.0, float(jitter_pct))
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, tick: Callable[[], None]) -> None:
        with self._lock:
            if self.running:
                return
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, args=(tick,), daemon=True)
            self._thread.start()

    def _run(self, tick: Callable[[], None]) -> None:
        while not self._stop.is_set():
            try:
                tick()
            except Exception:
                pass
            _jittered_sleep(self.interval_ms / 1000.0, self.jitter_pct)

    def stop(self, wait: bool = True) -> None:
        self._stop.set()
        t = self._thread
        if wait and t is not None and t.is_alive() and t is not threading.current_thread():
            t.join(timeout=1.0)


class KeyPresserJob(_LoopJob):
    """ drueckt eine Taste wiederholt (oder haelt sie gedrueckt im Modus 'hold') """

    def __init__(self, key_name: str, interval_ms: int = 100, jitter_pct: float = 0.0,
                 mode: str = "repeat") -> None:
        super().__init__(interval_ms, jitter_pct)
        self.key_name = key_name
        self.mode = mode
        self._kbd = KbdController()
        self._held = False

    def _tick(self) -> None:
        key = resolve_key(self.key_name)
        if self.mode == "hold":
            if not self._held:
                self._kbd.press(key)
                self._held = True
            time.sleep(0.05)
        else:
            self._kbd.press(key)
            self._kbd.release(key)

    def start(self) -> None:  # type: ignore[override]
        super().start(self._tick)

    def stop(self, wait: bool = True) -> None:
        super().stop(wait)
        if self._held:
            try:
                self._kbd.release(resolve_key(self.key_name))
            except Exception:
                pass
            self._held = False


class MouseClickerJob(_LoopJob):
    """ klickt mit einer Maustaste – an aktueller oder fester Position """

    def __init__(self, button: str = "left", clicks: int = 1,
                 position: Optional[tuple[int, int]] = None,
                 interval_ms: int = 100, jitter_pct: float = 0.0) -> None:
        super().__init__(interval_ms, jitter_pct)
        self.button_name = button
        self.button = _BUTTONS.get(button, Button.left)
        self.clicks = max(1, int(clicks))
        self.position = position
        self._mouse = MouseController()

    def _tick(self) -> None:
        if self.position is not None:
            self._mouse.position = (int(self.position[0]), int(self.position[1]))
        for _ in range(self.clicks):
            self._mouse.click(self.button, 1)
            time.sleep(0.01)


class ScrollJob(_LoopJob):
    """ scrollt das Mausrad in eine Richtung """

    def __init__(self, direction: int = 1, amount: int = 3,
                 interval_ms: int = 100, jitter_pct: float = 0.0) -> None:
        super().__init__(interval_ms, jitter_pct)
        self.direction = 1 if direction >= 0 else -1
        self.amount = max(1, abs(int(amount)))
        self._mouse = MouseController()

    def _tick(self) -> None:
        self._mouse.scroll(0, self.direction * self.amount)


class MacroRecorder:
    """ zeichnet Tastatur- und Mausereignisse mit Zeitstempeln auf """

    def __init__(self) -> None:
        self._events: list[dict] = []
        self._t0: Optional[float] = None
        self._listeners: list = []
        self.recording = False

    def start(self) -> None:
        self._events = []
        self._t0 = time.perf_counter()
        self.recording = True

        def now() -> float:
            return time.perf_counter() - (self._t0 or time.perf_counter())

        def on_press(key) -> None:
            name = key_to_name(key)
            if name:
                self._events.append({"t": now(), "type": "key_down", "key": name})

        def on_release(key) -> None:
            name = key_to_name(key)
            if name:
                self._events.append({"t": now(), "type": "key_up", "key": name})

        def on_click(x, y, button, pressed) -> None:
            bname = {v: k for k, v in _BUTTONS.items()}.get(button, "left")
            self._events.append({"t": now(), "type": "click", "button": bname,
                                 "pressed": bool(pressed), "x": int(x), "y": int(y)})

        def on_scroll(x, y, dx, dy) -> None:
            self._events.append({"t": now(), "type": "scroll", "dy": int(dy),
                                 "x": int(x), "y": int(y)})

        self._listeners = [
            keyboard.Listener(on_press=on_press, on_release=on_release),
            mouse.Listener(on_click=on_click, on_scroll=on_scroll),
        ]
        for listener in self._listeners:
            listener.start()

    def stop(self) -> list[dict]:
        self.recording = False
        for listener in self._listeners:
            try:
                listener.stop()
            except Exception:
                pass
        self._listeners = []
        return list(self._events)

    @property
    def events(self) -> list[dict]:
        return list(self._events)


class MacroPlayer:
    """ spielt aufgezeichnete Makros ab (mit Wiederholungen und Geschwindigkeit) """

    def __init__(self) -> None:
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._kbd = KbdController()
        self._mouse = MouseController()

    @property
    def playing(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def play(self, events: list[dict], loops: int = 1, speed: float = 1.0) -> None:
        if self.playing or not events:
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, args=(list(events), int(loops), max(0.1, float(speed))), daemon=True)
        self._thread.start()

    def _run(self, events: list[dict], loops: int, speed: float) -> None:
        n = 0
        while not self._stop.is_set():
            n += 1
            if loops > 0 and n > loops:
                break
            prev = 0.0
            for ev in events:
                if self._stop.is_set():
                    break
                dt = (ev.get("t", 0.0) - prev) / speed
                if dt > 0:
                    time.sleep(dt)
                prev = ev.get("t", 0.0)
                self._dispatch(ev)

    def _dispatch(self, ev: dict) -> None:
        try:
            etype = ev["type"]
            if etype == "key_down":
                self._kbd.press(resolve_key(ev["key"]))
            elif etype == "key_up":
                self._kbd.release(resolve_key(ev["key"]))
            elif etype == "click":
                btn = _BUTTONS.get(ev.get("button", "left"), Button.left)
                if ev.get("pressed", True):
                    self._mouse.position = (int(ev["x"]), int(ev["y"]))
                    self._mouse.press(btn)
                else:
                    self._mouse.release(btn)
            elif etype == "scroll":
                self._mouse.position = (int(ev["x"]), int(ev["y"]))
                self._mouse.scroll(0, int(ev.get("dy", 0)))
        except Exception:
            pass

    def stop(self) -> None:
        self._stop.set()
        t = self._thread
        if t is not None and t.is_alive() and t is not threading.current_thread():
            t.join(timeout=1.0)


class HotkeyManager:
    """ verwaltet globale Hotkeys ueber pynput.GlobalHotKeys """

    def __init__(self) -> None:
        self._listener: Optional[keyboard.GlobalHotKeys] = None

    def update(self, mapping: dict[str, Callable[[], None]]) -> None:
        self.stop()
        mapping = {k: v for k, v in mapping.items() if k}
        if mapping:
            self._listener = keyboard.GlobalHotKeys(mapping)
            self._listener.start()

    def stop(self) -> None:
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None


class Engine:
    """ Fassade: haelt alle Jobs, Rekorder, Player und Hotkeys """

    def __init__(self) -> None:
        self.key_jobs: list[KeyPresserJob] = []
        self.mouse_job: Optional[MouseClickerJob] = None
        self.scroll_job: Optional[ScrollJob] = None
        self.recorder = MacroRecorder()
        self.player = MacroPlayer()
        self.hotkeys = HotkeyManager()

    def panic_stop(self) -> None:
        """ stoppt sofort alles (Panic-Funktion) """
        for job in self.key_jobs:
            job.stop(wait=False)
        if self.mouse_job:
            self.mouse_job.stop(wait=False)
        if self.scroll_job:
            self.scroll_job.stop(wait=False)
        self.player.stop()

    def active_count(self) -> int:
        n = sum(1 for j in self.key_jobs if j.running)
        if self.mouse_job and self.mouse_job.running:
            n += 1
        if self.scroll_job and self.scroll_job.running:
            n += 1
        if self.player.playing:
            n += 1
        return n
