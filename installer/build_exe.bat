@echo off
REM ============================================================
REM  Baut die portable EXE-Datei mit PyInstaller
REM  Ergebnis: dist\AutomaticKeyboardPresser.exe
REM ============================================================
cd /d "%~dp0.."

echo [1/4] Abhaengigkeiten installieren ...
python -m pip install -r app\requirements.txt
python -m pip install pyinstaller

echo [2/4] Icon generieren ...
python app\assets\make_icon.py

echo [3/4] PyInstaller-Build ...
pyinstaller --noconfirm --clean --onefile --windowed ^
    --name "AutomaticKeyboardPresser" ^
    --icon "app\assets\icon.ico" ^
    --hidden-import pynput.keyboard._win32 ^
    --hidden-import pynput.mouse._win32 ^
    --add-data "app\assets\icon.ico;assets" ^
    app\main.py

echo [4/4] Fertig! EXE liegt in: dist\AutomaticKeyboardPresser.exe
echo        Installer danach mit Inno Setup bauen: installer\installer.iss
pause
