# ⌨️ Automatic Keyboard Presser

**Kostenloser, installierbarer Auto-Key-Presser & Maus-Clicker für Windows** – mit mehreren Tasten gleichzeitig, einstellbarer CPS, globalen Hotkeys, Makro-Rekorder, Profilen und einem modernen dunklen Design. 100 % Open Source (MIT).

🌐 Projekt-Website: `website/` in diesem Repo (index.html öffnen oder deployen)
📦 Download: [Releases](https://github.com/bestprogrammer212/automatic_keyboard/releases)

---

## ✨ Features

| Bereich | Funktionen |
|---|---|
| ⌨️ **Key-Presser** | Mehrere Tasten gleichzeitig, jede mit eigenem Intervall (ms), Live-CPS-Anzeige, optionaler Zufalls-Jitter (± %), Taste per Dropdown oder „🎯 Erfassen“ wählen, einzeln oder alle starten/stoppen |
| 🖱️ **Maus-Clicker** | Links/Rechts/Mitte, Einfach- oder Doppelklick, an aktueller oder fester X/Y-Position (per „📌 übernehmen“), Mausrad scrollen (hoch/runter, Schritte, Intervall) |
| 🎯 **Globale Hotkeys** | Start/Stopp (Standard `F6`), Maus an/aus (`F7`), PANIC – stoppt sofort alles (`F8`) – frei wählbar, funktionieren auch im Vollbild |
| 🎬 **Makros** | Tastatur + Maus + Scroll aufzeichnen (mit Timing), beliebig oft oder endlos abspielen, Geschwindigkeit skalierbar, Makros speichern/laden/löschen |
| 👤 **Profile** | Komplette Setups (Tasten + Intervalle + Einstellungen) als Profil speichern und laden |
| 🗔 **Komfort** | System-Tray-Modus, Autostart mit Windows (minimiert), „Immer im Vordergrund“, Deinstaller, Einstellungen liegen in `%APPDATA%\AutomaticKeyboardPresser` |

## ⬇️ Installation (Endanwender)

1. Neueste `AutomaticKeyboardPresser-Setup-*.exe` unter [Releases](https://github.com/bestprogrammer212/automatic_keyboard/releases) herunterladen
2. Ausführen und dem Installer folgen (Startmenü + Desktop-Verknüpfung, Deinstaller inklusive)
3. App starten, Taste wählen, Intervall einstellen, `▶ Start` oder Hotkey `F6` drücken

**Systemvoraussetzungen:** Windows 10/11 (64-Bit)

## 🛠️ Selbst bauen (Entwickler)

```bat
git clone https://github.com/bestprogrammer212/automatic_keyboard.git
cd automatic_keyboard

REM 1) Abhängigkeiten + EXE bauen
installer\build_exe.bat
REM    -> dist\AutomaticKeyboardPresser.exe

REM 2) Installer bauen (Inno Setup 6 installiert vorausgesetzt)
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\installer.iss
REM    -> dist-installer\AutomaticKeyboardPresser-Setup-1.0.0.exe
```

Manuell ohne Batch-Datei:

```bat
python -m pip install -r app\requirements.txt pyinstaller
python app\assets\make_icon.py
pyinstaller --onefile --windowed --name AutomaticKeyboardPresser --icon app\assets\icon.ico app\main.py
```

## 🗂️ Projektstruktur

```
automatic_keyboard/
├── app/
│   ├── main.py               # Einstiegspunkt
│   ├── requirements.txt
│   ├── core/
│   │   ├── engine.py         # Key-/Maus-Jobs, Makro-Rekorder/Player, globale Hotkeys
│   │   ├── keys.py           # Tasten-Mapping, Erfassung, deutsche Labels
│   │   └── storage.py        # Einstellungen, Profile, Makros, Autostart (Registry)
│   ├── ui/
│   │   ├── window.py         # komplettes Hauptfenster (customtkinter)
│   │   └── theme.py          # Farbschema
│   └── assets/make_icon.py   # generiert icon.ico (Pillow)
├── installer/
│   ├── build_exe.bat         # PyInstaller-Build
│   └── installer.iss         # Inno-Setup-Installer (nicht-portabel, mit Deinstaller)
└── website/                  # Landingpage (statisch, deutsch)
    ├── index.html
    ├── css/style.css
    ├── js/main.js
    └── assets/logo.svg
```

## 🧰 Tech-Stack

- **Python 3** · [customtkinter](https://github.com/TomSchimansky/CustomTkinter) (modernes Dark-UI)
- [pynput](https://github.com/moses-palmer/pynput) (Tastatur/Maus via Windows SendInput)
- [pystray](https://github.com/moses-palmer/pystray) + Pillow (Tray-Icon)
- PyInstaller (EXE) + Inno Setup (Installer)

## ⚠️ Hinweis

Bitte verantwortungsvoll nutzen: Beachte die Nutzungsbedingungen von Spielen und Anwendungen. Die App ist ein Werkzeug für Automatisierung (eigene Programme, repetitive Aufgaben, Barrierefreiheit) – setze sie nicht ein, um Regeln zu umgehen oder andere zu benachteiligen.

## 📄 Lizenz

[MIT](LICENSE) © bestprogrammer212
