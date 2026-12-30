"""Hauptfenster der Anwendung (customtkinter, dunkles Design)."""
from __future__ import annotations

import os
import queue
import threading
import time

import customtkinter as ctk
from pynput.mouse import Controller as MouseController

from core import storage
from core.engine import Engine, KeyPresserJob, MouseClickerJob, ScrollJob
from core.keys import KEY_NAMES, capture_key, display_label, hotkey_format
from ui.theme import (ACCENT, ACCENT2, AMBER, BG, BORDER, FONT, GREEN, MUTED,
                      PANEL, PANEL2, RED, TEXT)

VERSION = "1.0.0"

ctk.set_appearance_mode("dark")


def _int(entry: ctk.CTkEntry, default: int) -> int:
    try:
        return max(1, int(entry.get().strip()))
    except (ValueError, AttributeError):
        return default


def _float(entry: ctk.CTkEntry, default: float) -> float:
    try:
        return max(0.0, float(entry.get().strip().replace(",", ".")))
    except (ValueError, AttributeError):
        return default


class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"Automatic Keyboard Presser v{VERSION}")
        self.geometry("1000x700")
        self.minsize(900, 620)
        self.configure(fg_color=BG)

        self._q: queue.Queue = queue.Queue()
        self.engine = Engine()
        self.settings = storage.load_settings()
        self._job_rows: dict[int, dict] = {}
        self._last_events: list[dict] = []
        self._rec_start = 0.0
        self._tray = None
        self._tray_thread: threading.Thread | None = None

        self._build_header()
        self._build_tabs()
        self._build_statusbar()

        self._apply_settings()
        self._setup_hotkeys()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(200, self._poll)

    # ------------------------------------------------------------- Header
    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=14,
                              border_width=1, border_color=BORDER)
        header.pack(fill="x", padx=14, pady=(14, 8))

        logo = ctk.CTkLabel(header, text="⌨️", font=(FONT, 28), width=52, height=52,
                            fg_color=ACCENT, corner_radius=12, text_color="white")
        logo.pack(side="left", padx=(12, 10), pady=10)

        titles = ctk.CTkFrame(header, fg_color="transparent")
        titles.pack(side="left", fill="y", pady=8)
        ctk.CTkLabel(titles, text="Automatic Keyboard Presser",
                     font=(FONT, 20, "bold"), text_color=TEXT, anchor="w").pack(anchor="w")
        ctk.CTkLabel(titles,
                     text=f"Version {VERSION} · Tastatur- & Maus-Automatisierung für Windows",
                     font=(FONT, 12), text_color=MUTED, anchor="w").pack(anchor="w")

        right = ctk.CTkFrame(header, fg_color="transparent")
        right.pack(side="right", padx=12)
        ctk.CTkButton(right, text="⏹ PANIC", fg_color=RED, hover_color="#ff6b85",
                      font=(FONT, 13, "bold"), width=110,
                      command=lambda: self._q.put(("panic",))).pack(side="right", pady=10)
        ctk.CTkButton(right, text="🗕 Tray", fg_color=PANEL2, border_width=1,
                      border_color=BORDER, font=(FONT, 12), width=80,
                      command=self._minimize_to_tray).pack(side="right", padx=(0, 8), pady=10)

    # ------------------------------------------------------------- Tabs
    def _build_tabs(self) -> None:
        self.tabview = ctk.CTkTabview(self, fg_color=PANEL, segmented_button_fg_color=PANEL2,
                                      segmented_button_selected_color=ACCENT,
                                      text_color=TEXT, border_width=1, border_color=BORDER,
                                      corner_radius=14, font=(FONT, 13, "bold"))
        self.tabview.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        self.tab_keys = self.tabview.add("⌨️  Key-Presser")
        self.tab_mouse = self.tabview.add("🖱️  Maus-Clicker")
        self.tab_macro = self.tabview.add("🎬  Makros")
        self.tab_settings = self.tabview.add("⚙️  Einstellungen")

        self._build_key_tab(self.tab_keys)
        self._build_mouse_tab(self.tab_mouse)
        self._build_macro_tab(self.tab_macro)
        self._build_settings_tab(self.tab_settings)

    # ------------------------------------------------------- Key-Presser
    def _build_key_tab(self, tab) -> None:
        add = ctk.CTkFrame(tab, fg_color=PANEL2, corner_radius=12, border_width=1, border_color=BORDER)
        add.pack(fill="x", padx=12, pady=10)
        ctk.CTkLabel(add, text="Taste:", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(12, 6))
        self.key_combo = ctk.CTkComboBox(add, values=KEY_NAMES, width=190, font=(FONT, 13))
        self.key_combo.set("space")
        self.key_combo.pack(side="left", padx=4)
        ctk.CTkButton(add, text="🎯 Erfassen", width=105, fg_color=PANEL, border_width=1,
                      border_color=BORDER, command=self._capture_key).pack(side="left", padx=4)
        ctk.CTkLabel(add, text="Intervall (ms):", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(14, 6))
        self.key_interval = ctk.CTkEntry(add, width=80, font=(FONT, 13))
        self.key_interval.insert(0, "100")
        self.key_interval.pack(side="left", padx=4)
        ctk.CTkLabel(add, text="Jitter (%):", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(10, 6))
        self.key_jitter = ctk.CTkEntry(add, width=60, font=(FONT, 13))
        self.key_jitter.insert(0, "0")
        self.key_jitter.pack(side="left", padx=4)
        ctk.CTkButton(add, text="➕ Hinzufügen", fg_color=ACCENT, hover_color="#8f73ff",
                      font=(FONT, 13, "bold"), command=self._add_key_job).pack(side="left", padx=(12, 12))

        listwrap = ctk.CTkFrame(tab, fg_color="transparent")
        listwrap.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        head = ctk.CTkFrame(listwrap, fg_color=PANEL2, corner_radius=10, height=34)
        head.pack(fill="x", pady=(0, 6))
        for txt, w in [("Status", 70), ("Taste", 200), ("Intervall (ms)", 130), ("CPS", 90), ("Aktion", 240)]:
            ctk.CTkLabel(head, text=txt, font=(FONT, 12, "bold"), text_color=MUTED, width=w).pack(side="left", padx=8)

        self.jobs_frame = ctk.CTkScrollableFrame(listwrap, fg_color=PANEL, corner_radius=12,
                                                border_width=1, border_color=BORDER)
        self.jobs_frame.pack(fill="both", expand=True)
        self._empty_label = ctk.CTkLabel(
            self.jobs_frame,
            text="Noch keine Tasten hinzugefügt – oben eine Taste wählen und „➕ Hinzufügen“ klicken.",
            text_color=MUTED, font=(FONT, 13))
        self._empty_label.pack(pady=30)

        bottom = ctk.CTkFrame(tab, fg_color="transparent")
        bottom.pack(fill="x", padx=12, pady=(0, 12))
        ctk.CTkButton(bottom, text="▶ Alle starten", fg_color=GREEN, hover_color="#4ade9d",
                      text_color="#06281c", font=(FONT, 13, "bold"), width=140,
                      command=lambda: self._q.put(("start_all_keys",))).pack(side="left")
        ctk.CTkButton(bottom, text="⏹ Alle stoppen", fg_color=RED, hover_color="#ff6b85",
                      font=(FONT, 13, "bold"), width=140,
                      command=lambda: self._q.put(("stop_all_keys",))).pack(side="left", padx=8)
        self.key_hotkey_label = ctk.CTkLabel(bottom, text="", font=(FONT, 12), text_color=MUTED)
        self.key_hotkey_label.pack(side="right")

    def _cps_text(self, interval_ms: int) -> str:
        return f"{1000.0 / max(1, interval_ms):.1f}/s"

    def _capture_key(self) -> None:
        self.key_combo.configure(state="disabled")

        def work():
            name = capture_key(timeout=8.0)
            self._q.put(("captured_key", name))

        threading.Thread(target=work, daemon=True).start()
        ctk.CTkLabel  # noqa: keep import used
        self._set_hint("🎯 Jetzt eine Taste drücken …")

    def _add_key_job(self) -> None:
        name = self.key_combo.get()
        interval = _int(self.key_interval, 100)
        jitter = _float(self.key_jitter, 0.0)
        job = KeyPresserJob(name, interval_ms=interval, jitter_pct=jitter)
        self.engine.key_jobs.append(job)
        self._build_job_row(job)
        self._refresh_empty_label()

    def _build_job_row(self, job: KeyPresserJob) -> None:
        row = ctk.CTkFrame(self.jobs_frame, fg_color=PANEL2, corner_radius=10,
                           border_width=1, border_color=BORDER)
        row.pack(fill="x", pady=4, padx=6)
        dot = ctk.CTkLabel(row, text="●", font=(FONT, 14), text_color=MUTED, width=70)
        dot.pack(side="left", padx=8)
        ctk.CTkLabel(row, text=display_label(job.key_name), font=(FONT, 13, "bold"),
                     text_color=TEXT, width=200).pack(side="left", padx=8)
        iv = ctk.CTkEntry(row, width=120, font=(FONT, 12))
        iv.insert(0, str(job.interval_ms))
        iv.pack(side="left", padx=8)
        cps = ctk.CTkLabel(row, text=self._cps_text(job.interval_ms), font=(FONT, 12),
                           text_color=ACCENT2, width=90)
        cps.pack(side="left", padx=8)

        def on_iv(_e=None, j=job, e=iv, c=cps):
            try:
                j.interval_ms = max(1, int(e.get()))
                c.configure(text=self._cps_text(j.interval_ms))
            except ValueError:
                pass

        iv.bind("<KeyRelease>", on_iv)
        btn = ctk.CTkButton(row, text="▶ Start", width=90, fg_color=GREEN, text_color="#06281c",
                            font=(FONT, 12, "bold"), command=lambda j=job: self._toggle_job(j))
        btn.pack(side="left", padx=4)
        ctk.CTkButton(row, text="🗑", width=40, fg_color=PANEL, border_width=1,
                      border_color=BORDER, command=lambda j=job: self._remove_job(j)).pack(side="left", padx=8)
        self._job_rows[id(job)] = {"row": row, "dot": dot, "btn": btn}

    def _toggle_job(self, job: KeyPresserJob) -> None:
        if job.running:
            job.stop()
        else:
            job.start()

    def _remove_job(self, job: KeyPresserJob) -> None:
        job.stop(wait=False)
        if job in self.engine.key_jobs:
            self.engine.key_jobs.remove(job)
        entry = self._job_rows.pop(id(job), None)
        if entry:
            entry["row"].destroy()
        self._refresh_empty_label()

    def _refresh_empty_label(self) -> None:
        if self.engine.key_jobs:
            self._empty_label.pack_forget()
        else:
            self._empty_label.pack(pady=30)

    def _start_all_keys(self) -> None:
        for job in self.engine.key_jobs:
            job.start()

    def _stop_all_keys(self) -> None:
        for job in self.engine.key_jobs:
            job.stop(wait=False)

    # ------------------------------------------------------ Maus-Clicker
    def _build_mouse_tab(self, tab) -> None:
        card = ctk.CTkFrame(tab, fg_color=PANEL, corner_radius=12, border_width=1, border_color=BORDER)
        card.pack(fill="x", padx=12, pady=10)
        ctk.CTkLabel(card, text="🖱️  Maus-Clicker", font=(FONT, 16, "bold"), text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 6))

        row1 = ctk.CTkFrame(card, fg_color="transparent")
        row1.pack(fill="x", padx=14, pady=5)
        ctk.CTkLabel(row1, text="Maustaste:", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(0, 8))
        self.mouse_btn_seg = ctk.CTkSegmentedButton(row1, values=["Links", "Rechts", "Mitte"],
                                                    selected_color=ACCENT, font=(FONT, 13))
        self.mouse_btn_seg.set("Links")
        self.mouse_btn_seg.pack(side="left", padx=4)
        ctk.CTkLabel(row1, text="Klickart:", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(18, 8))
        self.mouse_click_seg = ctk.CTkSegmentedButton(row1, values=["Einfach", "Doppel"],
                                                      selected_color=ACCENT, font=(FONT, 13))
        self.mouse_click_seg.set("Einfach")
        self.mouse_click_seg.pack(side="left", padx=4)

        row2 = ctk.CTkFrame(card, fg_color="transparent")
        row2.pack(fill="x", padx=14, pady=5)
        self.mouse_pos_seg = ctk.CTkSegmentedButton(row2, values=["📍 Aktuelle Position", "🎯 Feste Position"],
                                                    selected_color=ACCENT, font=(FONT, 13), width=200)
        self.mouse_pos_seg.set("📍 Aktuelle Position")
        self.mouse_pos_seg.pack(side="left", padx=(0, 8))
        ctk.CTkLabel(row2, text="X:", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(10, 4))
        self.pos_x = ctk.CTkEntry(row2, width=70, font=(FONT, 13), placeholder_text="x")
        self.pos_x.pack(side="left", padx=2)
        ctk.CTkLabel(row2, text="Y:", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(8, 4))
        self.pos_y = ctk.CTkEntry(row2, width=70, font=(FONT, 13), placeholder_text="y")
        self.pos_y.pack(side="left", padx=2)
        ctk.CTkButton(row2, text="📌 Position übernehmen", width=170, fg_color=PANEL2,
                      border_width=1, border_color=BORDER, font=(FONT, 12),
                      command=self._pick_position).pack(side="left", padx=(12, 0))

        row3 = ctk.CTkFrame(card, fg_color="transparent")
        row3.pack(fill="x", padx=14, pady=(5, 12))
        ctk.CTkLabel(row3, text="Intervall (ms):", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(0, 6))
        self.mouse_interval = ctk.CTkEntry(row3, width=80, font=(FONT, 13))
        self.mouse_interval.insert(0, "100")
        self.mouse_interval.pack(side="left", padx=4)
        ctk.CTkLabel(row3, text="Jitter (%):", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(10, 6))
        self.mouse_jitter = ctk.CTkEntry(row3, width=60, font=(FONT, 13))
        self.mouse_jitter.insert(0, "0")
        self.mouse_jitter.pack(side="left", padx=4)
        self.mouse_cps = ctk.CTkLabel(row3, text=self._cps_text(100), font=(FONT, 12), text_color=ACCENT2, width=80)
        self.mouse_cps.pack(side="left", padx=8)

        def on_miv(_e=None):
            self.mouse_cps.configure(text=self._cps_text(_int(self.mouse_interval, 100)))

        self.mouse_interval.bind("<KeyRelease>", on_miv)
        self.mouse_toggle_btn = ctk.CTkButton(row3, text="▶ Maus starten", width=150, fg_color=GREEN,
                                              text_color="#06281c", font=(FONT, 13, "bold"),
                                              command=lambda: self._q.put(("toggle_mouse",)))
        self.mouse_toggle_btn.pack(side="left", padx=(14, 4))
        self.mouse_hotkey_label = ctk.CTkLabel(row3, text="", font=(FONT, 12), text_color=MUTED)
        self.mouse_hotkey_label.pack(side="right")

        # --- Scroll ---
        scard = ctk.CTkFrame(tab, fg_color=PANEL, corner_radius=12, border_width=1, border_color=BORDER)
        scard.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkLabel(scard, text="🖱️‍🪲  Mausrad scrollen", font=(FONT, 16, "bold"), text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 6))
        srow = ctk.CTkFrame(scard, fg_color="transparent")
        srow.pack(fill="x", padx=14, pady=(5, 12))
        ctk.CTkLabel(srow, text="Richtung:", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(0, 8))
        self.scroll_dir_seg = ctk.CTkSegmentedButton(srow, values=["Hoch", "Runter"], selected_color=ACCENT, font=(FONT, 13))
        self.scroll_dir_seg.set("Hoch")
        self.scroll_dir_seg.pack(side="left", padx=4)
        ctk.CTkLabel(srow, text="Schritte:", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(14, 6))
        self.scroll_amount = ctk.CTkEntry(srow, width=60, font=(FONT, 13))
        self.scroll_amount.insert(0, "3")
        self.scroll_amount.pack(side="left", padx=4)
        ctk.CTkLabel(srow, text="Intervall (ms):", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(14, 6))
        self.scroll_interval = ctk.CTkEntry(srow, width=80, font=(FONT, 13))
        self.scroll_interval.insert(0, "100")
        self.scroll_interval.pack(side="left", padx=4)
        self.scroll_toggle_btn = ctk.CTkButton(srow, text="▶ Scroll starten", width=150, fg_color=ACCENT,
                                               hover_color="#8f73ff", font=(FONT, 13, "bold"),
                                               command=lambda: self._q.put(("toggle_scroll",)))
        self.scroll_toggle_btn.pack(side="left", padx=(14, 0))

    def _pick_position(self) -> None:
        x, y = MouseController().position
        self.pos_x.delete(0, "end")
        self.pos_x.insert(0, str(int(x)))
        self.pos_y.delete(0, "end")
        self.pos_y.insert(0, str(int(y)))
        self.mouse_pos_seg.set("🎯 Feste Position")

    def _toggle_mouse(self) -> None:
        if self.engine.mouse_job and self.engine.mouse_job.running:
            self.engine.mouse_job.stop()
            return
        btn = {"Links": "left", "Rechts": "right", "Mitte": "middle"}[self.mouse_btn_seg.get()]
        clicks = 2 if self.mouse_click_seg.get() == "Doppel" else 1
        interval = _int(self.mouse_interval, 100)
        jitter = _float(self.mouse_jitter, 0.0)
        pos = None
        if self.mouse_pos_seg.get().startswith("🎯"):
            try:
                pos = (int(self.pos_x.get()), int(self.pos_y.get()))
            except ValueError:
                pos = None
        job = MouseClickerJob(button=btn, clicks=clicks, position=pos,
                              interval_ms=interval, jitter_pct=jitter)
        self.engine.mouse_job = job
        job.start()

    def _toggle_scroll(self) -> None:
        if self.engine.scroll_job and self.engine.scroll_job.running:
            self.engine.scroll_job.stop()
            return
        direction = 1 if self.scroll_dir_seg.get() == "Hoch" else -1
        amount = _int(self.scroll_amount, 3)
        interval = _int(self.scroll_interval, 100)
        job = ScrollJob(direction=direction, amount=amount, interval_ms=interval)
        self.engine.scroll_job = job
        job.start()

    # ------------------------------------------------------------ Makros
    def _build_macro_tab(self, tab) -> None:
        rec = ctk.CTkFrame(tab, fg_color=PANEL, corner_radius=12, border_width=1, border_color=BORDER)
        rec.pack(fill="x", padx=12, pady=10)
        ctk.CTkLabel(rec, text="🎬  Makro aufnehmen", font=(FONT, 16, "bold"), text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 6))
        rrow = ctk.CTkFrame(rec, fg_color="transparent")
        rrow.pack(fill="x", padx=14, pady=(5, 12))
        self.rec_btn = ctk.CTkButton(rrow, text="⏺ Aufnehmen", width=150, fg_color=RED,
                                     hover_color="#ff6b85", font=(FONT, 13, "bold"),
                                     command=self._toggle_record)
        self.rec_btn.pack(side="left")
        self.rec_label = ctk.CTkLabel(rrow, text="Bereit – 0 Ereignisse", font=(FONT, 13), text_color=MUTED)
        self.rec_label.pack(side="left", padx=14)

        play = ctk.CTkFrame(tab, fg_color=PANEL, corner_radius=12, border_width=1, border_color=BORDER)
        play.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkLabel(play, text="▶️  Makro abspielen", font=(FONT, 16, "bold"), text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 6))
        prow = ctk.CTkFrame(play, fg_color="transparent")
        prow.pack(fill="x", padx=14, pady=(5, 12))
        ctk.CTkLabel(prow, text="Wiederholungen (0 = endlos):", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(0, 6))
        self.macro_loops = ctk.CTkEntry(prow, width=60, font=(FONT, 13))
        self.macro_loops.insert(0, "1")
        self.macro_loops.pack(side="left", padx=4)
        ctk.CTkLabel(prow, text="Geschwindigkeit:", font=(FONT, 13), text_color=MUTED).pack(side="left", padx=(14, 6))
        self.macro_speed = ctk.CTkEntry(prow, width=60, font=(FONT, 13))
        self.macro_speed.insert(0, "1.0")
        self.macro_speed.pack(side="left", padx=4)
        ctk.CTkButton(prow, text="▶ Abspielen", width=130, fg_color=GREEN, text_color="#06281c",
                      font=(FONT, 13, "bold"), command=self._play_current_macro).pack(side="left", padx=(14, 4))
        self.macro_stop_btn = ctk.CTkButton(prow, text="⏹ Stopp", width=90, fg_color=RED,
                                            hover_color="#ff6b85", font=(FONT, 13, "bold"),
                                            command=self.engine.player.stop)
        self.macro_stop_btn.pack(side="left", padx=4)

        save = ctk.CTkFrame(tab, fg_color=PANEL, corner_radius=12, border_width=1, border_color=BORDER)
        save.pack(fill="x", padx=12, pady=(0, 12))
        ctk.CTkLabel(save, text="💾  Makros speichern & laden", font=(FONT, 16, "bold"), text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 6))
        srow = ctk.CTkFrame(save, fg_color="transparent")
        srow.pack(fill="x", padx=14, pady=(5, 12))
        self.macro_name = ctk.CTkEntry(srow, width=180, font=(FONT, 13), placeholder_text="Name des Makros")
        self.macro_name.pack(side="left", padx=(0, 6))
        ctk.CTkButton(srow, text="💾 Speichern", width=110, fg_color=ACCENT, hover_color="#8f73ff",
                      font=(FONT, 13, "bold"), command=self._save_macro).pack(side="left", padx=4)
        self.macro_combo = ctk.CTkComboBox(srow, values=storage.list_macros(), width=200, font=(FONT, 13))
        self.macro_combo.pack(side="left", padx=(14, 4))
        ctk.CTkButton(srow, text="📂 Laden", width=90, fg_color=PANEL2, border_width=1, border_color=BORDER,
                      command=self._load_macro).pack(side="left", padx=4)
        ctk.CTkButton(srow, text="🗑", width=40, fg_color=PANEL2, border_width=1, border_color=BORDER,
                      command=self._delete_macro).pack(side="left", padx=4)

    def _toggle_record(self) -> None:
        rec = self.engine.recorder
        if rec.recording:
            self._last_events = rec.stop()
            self.rec_btn.configure(text="⏺ Aufnehmen", fg_color=RED)
        else:
            rec.start()
            self._rec_start = time.time()
            self.rec_btn.configure(text="⏹ Aufnahme stoppen", fg_color=AMBER)

    def _play_current_macro(self) -> None:
        events = self._last_events or self.engine.recorder.events
        if not events:
            self._set_hint("⚠️ Erst ein Makro aufnehmen oder laden!")
            return
        loops = _int(self.macro_loops, 1)
        try:
            speed = max(0.1, float(self.macro_speed.get().strip().replace(",", ".")))
        except ValueError:
            speed = 1.0
        self.engine.player.play(events, loops=loops, speed=speed)

    def _save_macro(self) -> None:
        name = self.macro_name.get().strip()
        events = self._last_events or self.engine.recorder.events
        if not name or not events:
            self._set_hint("⚠️ Name eingeben und zuerst aufnehmen!")
            return
        storage.save_macro(name, events)
        self.macro_combo.configure(values=storage.list_macros())
        self._set_hint(f"✅ Makro „{name}“ gespeichert ({len(events)} Ereignisse).")

    def _load_macro(self) -> None:
        name = self.macro_combo.get()
        events = storage.load_macro(name)
        if events:
            self._last_events = events
            self._set_hint(f"📂 Makro „{name}“ geladen ({len(events)} Ereignisse). Zum Abspielen „▶ Abspielen“ klicken.")

    def _delete_macro(self) -> None:
        name = self.macro_combo.get()
        if name:
            storage.delete_macro(name)
            self.macro_combo.configure(values=storage.list_macros())

    # ------------------------------------------------------- Einstellungen
    def _build_settings_tab(self, tab) -> None:
        hk = ctk.CTkFrame(tab, fg_color=PANEL, corner_radius=12, border_width=1, border_color=BORDER)
        hk.pack(fill="x", padx=12, pady=10)
        ctk.CTkLabel(hk, text="🌐  Globale Hotkeys (funktionieren auch im Vollbild)", font=(FONT, 16, "bold"),
                     text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 6))
        self._hk_labels: dict[str, ctk.CTkLabel] = {}
        rows = [
            ("hotkey_start_stop", "Alle Tasten starten/stoppen"),
            ("hotkey_mouse", "Maus-Clicker starten/stoppen"),
            ("hotkey_panic", "PANIC – alles sofort stoppen"),
        ]
        for key, label in rows:
            r = ctk.CTkFrame(hk, fg_color="transparent")
            r.pack(fill="x", padx=14, pady=4)
            ctk.CTkLabel(r, text=label, font=(FONT, 13), text_color=TEXT, width=280, anchor="w").pack(side="left")
            lbl = ctk.CTkLabel(r, text=hotkey_format(self.settings.get(key, "")), font=(FONT, 13, "bold"),
                               text_color=ACCENT2, width=120)
            lbl.pack(side="left", padx=8)
            self._hk_labels[key] = lbl
            ctk.CTkButton(r, text="🎯 Erfassen", width=100, fg_color=PANEL2, border_width=1, border_color=BORDER,
                          command=lambda k=key: self._capture_hotkey(k)).pack(side="left", padx=8)

        opt = ctk.CTkFrame(tab, fg_color=PANEL, corner_radius=12, border_width=1, border_color=BORDER)
        opt.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkLabel(opt, text="🧩  Verhalten", font=(FONT, 16, "bold"), text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 6))
        self.chk_top = ctk.CTkCheckBox(opt, text="Immer im Vordergrund", font=(FONT, 13), text_color=TEXT,
                                       command=self._apply_settings)
        self.chk_top.pack(anchor="w", padx=14, pady=3)
        self.chk_tray = ctk.CTkCheckBox(opt, text="Beim Schließen ins Tray minimieren", font=(FONT, 13),
                                        text_color=TEXT, command=self._save_settings_now)
        self.chk_tray.pack(anchor="w", padx=14, pady=3)
        self.chk_min = ctk.CTkCheckBox(opt, text="Mit Windows minimiert starten (Autostart)", font=(FONT, 13),
                                       text_color=TEXT, command=self._on_autostart)
        self.chk_min.pack(anchor="w", padx=14, pady=(3, 12))

        prof = ctk.CTkFrame(tab, fg_color=PANEL, corner_radius=12, border_width=1, border_color=BORDER)
        prof.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkLabel(prof, text="👤  Profile (Einstellungen + Tasten speichern)", font=(FONT, 16, "bold"),
                     text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 6))
        prow = ctk.CTkFrame(prof, fg_color="transparent")
        prow.pack(fill="x", padx=14, pady=(5, 12))
        self.profile_name = ctk.CTkEntry(prow, width=180, font=(FONT, 13), placeholder_text="Profilname")
        self.profile_name.pack(side="left", padx=(0, 6))
        ctk.CTkButton(prow, text="💾 Speichern", width=110, fg_color=ACCENT, hover_color="#8f73ff",
                      font=(FONT, 13, "bold"), command=self._save_profile).pack(side="left", padx=4)
        self.profile_combo = ctk.CTkComboBox(prow, values=storage.list_profiles(), width=200, font=(FONT, 13))
        self.profile_combo.pack(side="left", padx=(14, 4))
        ctk.CTkButton(prow, text="📂 Laden", width=90, fg_color=PANEL2, border_width=1, border_color=BORDER,
                      command=self._load_profile).pack(side="left", padx=4)
        ctk.CTkButton(prow, text="🗑", width=40, fg_color=PANEL2, border_width=1, border_color=BORDER,
                      command=self._delete_profile).pack(side="left", padx=4)

        about = ctk.CTkFrame(tab, fg_color=PANEL, corner_radius=12, border_width=1, border_color=BORDER)
        about.pack(fill="x", padx=12, pady=(0, 12))
        ctk.CTkLabel(about, text="ℹ️  Über", font=(FONT, 16, "bold"), text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 4))
        ctk.CTkLabel(about,
                     text=(f"Automatic Keyboard Presser v{VERSION} – Open Source (MIT)\n"
                           f"Einstellungen & Makros: {storage.APP_DIR}\n"
                           "Bitte verantwortungsvoll nutzen und die Regeln von Spielen/Anwendungen einhalten."),
                     font=(FONT, 12), text_color=MUTED, justify="left").pack(anchor="w", padx=14, pady=(0, 12))

    def _capture_hotkey(self, settings_key: str) -> None:
        self._set_hint("🎯 Jetzt die Hotkey-Taste drücken …")

        def work():
            name = capture_key(timeout=8.0)
            self._q.put(("hotkey_captured", settings_key, name))

        threading.Thread(target=work, daemon=True).start()

    def _on_autostart(self) -> None:
        enabled = bool(self.chk_min.get())
        try:
            storage.set_autostart(enabled)
            self.settings["autostart"] = enabled
            self._set_hint("✅ Autostart aktiviert." if enabled else "Autostart deaktiviert.")
        except Exception as exc:
            self._set_hint(f"⚠️ Autostart fehlgeschlagen: {exc}")
        self._save_settings_now()

    def _save_profile(self) -> None:
        name = self.profile_name.get().strip()
        if not name:
            self._set_hint("⚠️ Bitte einen Profilnamen eingeben.")
            return
        data = {
            "settings": self.settings,
            "key_jobs": [{"key": j.key_name, "interval_ms": j.interval_ms, "jitter_pct": j.jitter_pct}
                         for j in self.engine.key_jobs],
        }
        storage.save_profile(name, data)
        self.profile_combo.configure(values=storage.list_profiles())
        self._set_hint(f"✅ Profil „{name}“ gespeichert.")

    def _load_profile(self) -> None:
        name = self.profile_combo.get()
        data = storage.load_profile(name)
        if not data:
            return
        for job in list(self.engine.key_jobs):
            self._remove_job(job)
        for jd in data.get("key_jobs", []):
            job = KeyPresserJob(jd["key"], interval_ms=jd.get("interval_ms", 100),
                                jitter_pct=jd.get("jitter_pct", 0.0))
            self.engine.key_jobs.append(job)
            self._build_job_row(job)
        self._refresh_empty_label()
        self.settings.update(data.get("settings", {}))
        self._apply_settings()
        self._setup_hotkeys()
        self._save_settings_now()
        self._set_hint(f"📂 Profil „{name}“ geladen.")

    def _delete_profile(self) -> None:
        name = self.profile_combo.get()
        if name:
            storage.delete_profile(name)
            self.profile_combo.configure(values=storage.list_profiles())

    # -------------------------------------------------------- Statusleiste
    def _build_statusbar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=10, height=36)
        bar.pack(fill="x", padx=14, pady=(0, 12))
        self.status_label = ctk.CTkLabel(bar, text="Bereit.", font=(FONT, 12), text_color=MUTED, anchor="w")
        self.status_label.pack(side="left", padx=12)
        self.active_label = ctk.CTkLabel(bar, text="Aktive Jobs: 0", font=(FONT, 12, "bold"),
                                         text_color=ACCENT2, anchor="e")
        self.active_label.pack(side="right", padx=12)

    def _set_hint(self, text: str) -> None:
        self.status_label.configure(text=text)

    # ------------------------------------------------------------- Hotkeys
    def _setup_hotkeys(self) -> None:
        s = self.settings
        mapping: dict[str, callable] = {}
        if s.get("hotkey_start_stop"):
            mapping[hotkey_format(s["hotkey_start_stop"])] = lambda: self._q.put(("toggle_all_keys",))
        if s.get("hotkey_mouse"):
            mapping[hotkey_format(s["hotkey_mouse"])] = lambda: self._q.put(("toggle_mouse",))
        if s.get("hotkey_panic"):
            mapping[hotkey_format(s["hotkey_panic"])] = lambda: self._q.put(("panic",))
        self.engine.hotkeys.update(mapping)
        self.key_hotkey_label.configure(
            text=f"⌨️ {hotkey_format(s.get('hotkey_start_stop', ''))}  ·  🖱️ {hotkey_format(s.get('hotkey_mouse', ''))}  ·  ⏹ {hotkey_format(s.get('hotkey_panic', ''))}")
        self.mouse_hotkey_label.configure(text=f"Hotkey: {hotkey_format(s.get('hotkey_mouse', ''))}")
        for key, lbl in self._hk_labels.items():
            lbl.configure(text=hotkey_format(s.get(key, "")))

    # ------------------------------------------------------------ Settings
    def _apply_settings(self) -> None:
        s = self.settings
        self.attributes("-topmost", bool(s.get("always_on_top", False)))
        self.chk_top.select() if s.get("always_on_top") else self.chk_top.deselect()
        self.chk_tray.select() if s.get("minimize_to_tray", True) else self.chk_tray.deselect()
        self.chk_min.select() if s.get("autostart") else self.chk_min.deselect()
        self._save_settings_now()

    def _save_settings_now(self) -> None:
        self.settings["always_on_top"] = bool(self.chk_top.get())
        self.settings["minimize_to_tray"] = bool(self.chk_tray.get())
        self.settings["autostart"] = bool(self.chk_min.get())
        self.settings["start_minimized"] = bool(self.chk_min.get())
        storage.save_settings(self.settings)
        self.attributes("-topmost", bool(self.settings["always_on_top"]))

    # ---------------------------------------------------------------- Tray
    def _ensure_tray(self) -> None:
        if self._tray is not None:
            return
        try:
            from PIL import Image, ImageDraw
            from pystray import Icon, Menu, MenuItem
        except Exception:
            self._set_hint("⚠️ Tray nicht verfügbar (pystray/Pillow fehlt).")
            return

        size = 64
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([4, 4, size - 4, size - 4], radius=16, fill=(124, 92, 255, 255))
        for r in range(3):
            cols = 8 if r < 2 else 3
            kw = (size - 24 - (cols - 1) * 3) / cols
            kh = 9
            for c in range(cols):
                x0 = 12 + c * (kw + 3)
                y0 = 14 + r * (kh + 3)
                fill = (34, 211, 238, 255) if (r, c) == (1, 4) else (255, 255, 255, 235)
                d.rounded_rectangle([x0, y0, x0 + kw, y0 + kh], radius=2, fill=fill)

        menu = Menu(
            MenuItem("Anzeigen", lambda: self._q.put(("show",))),
            MenuItem("Alle stoppen", lambda: self._q.put(("panic",))),
            MenuItem("Beenden", lambda: self._q.put(("quit",))),
        )
        self._tray = Icon("AutomaticKeyboardPresser", img, "Automatic Keyboard Presser", menu)
        self._tray_thread = threading.Thread(target=self._tray.run, daemon=True)
        self._tray_thread.start()

    def _minimize_to_tray(self) -> None:
        self._ensure_tray()
        self.withdraw()
        self._set_hint("Ins Tray minimiert – über das Tray-Icon wieder öffnen.")

    # ------------------------------------------------------------- Events
    def _panic(self) -> None:
        self.engine.panic_stop()
        self._set_hint("⏹ PANIC – alle Jobs gestoppt!")

    def _on_close(self) -> None:
        if self.settings.get("minimize_to_tray", True):
            self._minimize_to_tray()
        else:
            self._quit()

    def _quit(self) -> None:
        self.engine.panic_stop()
        self.engine.hotkeys.stop()
        if self._tray is not None:
            try:
                self._tray.stop()
            except Exception:
                pass
        self.destroy()

    # ---------------------------------------------------------------- Poll
    def _poll(self) -> None:
        try:
            while True:
                msg = self._q.get_nowait()
                kind = msg[0]
                if kind == "toggle_all_keys":
                    any_running = any(j.running for j in self.engine.key_jobs)
                    if any_running:
                        self._stop_all_keys()
                    else:
                        self._start_all_keys()
                elif kind == "start_all_keys":
                    self._start_all_keys()
                elif kind == "stop_all_keys":
                    self._stop_all_keys()
                elif kind == "toggle_mouse":
                    self._toggle_mouse()
                elif kind == "toggle_scroll":
                    self._toggle_scroll()
                elif kind == "panic":
                    self._panic()
                elif kind == "show":
                    self.deiconify()
                    self.lift()
                elif kind == "quit":
                    self._quit()
                    return
                elif kind == "captured_key":
                    name = msg[1]
                    if name:
                        self.key_combo.set(name)
                        self._set_hint(f"🎯 Erfasst: {display_label(name)}")
                    self.key_combo.configure(state="normal")
                elif kind == "hotkey_captured":
                    _, settings_key, name = msg
                    if name:
                        self.settings[settings_key] = name
                        storage.save_settings(self.settings)
                        self._setup_hotkeys()
                        self._set_hint(f"🎯 Hotkey gesetzt: {hotkey_format(name)}")
        except queue.Empty:
            pass

        # Job-Zeilen aktualisieren
        for job in list(self.engine.key_jobs):
            entry = self._job_rows.get(id(job))
            if not entry:
                continue
            running = job.running
            entry["dot"].configure(text_color=GREEN if running else MUTED)
            entry["btn"].configure(
                text="⏹ Stopp" if running else "▶ Start",
                fg_color=RED if running else GREEN,
                text_color="white" if running else "#06281c")

        mj = self.engine.mouse_job
        self.mouse_toggle_btn.configure(
            text="⏹ Maus stoppen" if (mj and mj.running) else "▶ Maus starten",
            fg_color=RED if (mj and mj.running) else GREEN,
            text_color="white" if (mj and mj.running) else "#06281c")
        sj = self.engine.scroll_job
        self.scroll_toggle_btn.configure(
            text="⏹ Scroll stoppen" if (sj and sj.running) else "▶ Scroll starten",
            fg_color=RED if (sj and sj.running) else ACCENT,
            text_color="white" if (sj and sj.running) else "white")

        rec = self.engine.recorder
        if rec.recording:
            dt = time.time() - self._rec_start
            self.rec_label.configure(
                text=f"🔴 Aufnahme läuft … {len(rec.events)} Ereignisse · {dt:.1f}s")
        elif self._last_events:
            self.rec_label.configure(text=f"{len(self._last_events)} Ereignisse bereit")

        self.active_label.configure(text=f"Aktive Jobs: {self.engine.active_count()}")
        self.after(200, self._poll)
