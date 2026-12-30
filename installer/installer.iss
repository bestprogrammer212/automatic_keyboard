; ============================================================
;  Inno-Setup-Installer fuer Automatic Keyboard Presser
;  Build:  "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\installer.iss
;  Ergebnis: dist-installer\AutomaticKeyboardPresser-Setup-1.0.0.exe
;  (installierbar mit Deinstaller, Startmenue- & Desktop-Verknuepfung)
; ============================================================
#define MyAppName "Automatic Keyboard Presser"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "bestprogrammer212"
#define MyAppURL "https://github.com/bestprogrammer212/automatic_keyboard"
#define MyAppExeName "AutomaticKeyboardPresser.exe"

[Setup]
AppId={{A7C0E1B2-3F4D-4E5A-9B8C-1D2E3F4A5B6C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\AutomaticKeyboardPresser
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=..\LICENSE
OutputDir=..\dist-installer
OutputBaseFilename=AutomaticKeyboardPresser-Setup-{#MyAppVersion}
SetupIconFile=..\app\assets\icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "startup"; Description: "Mit Windows starten (minimiert im Tray)"; GroupDescription: "Start:"; Flags: unchecked

[Files]
Source: "..\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--minimized"; Tasks: startup

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
