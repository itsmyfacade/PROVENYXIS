; PROVENYXIS Windows installer definition.
; User workspaces live under %USERPROFILE%\.provenyxis and remain outside the
; installation directory so uninstall does not remove user data.

#ifndef MyAppVersion
  #define MyAppVersion "0.1.0"
#endif

[Setup]
AppId={{9D6C19F0-CE03-4B2D-8A61-3AE6F6C0A1D5}
AppName=PROVENYXIS
AppVersion={#MyAppVersion}
AppVerName=PROVENYXIS {#MyAppVersion}
AppPublisher=PROVENYXIS
SetupIconFile=..\frontend\provenyxis.ico
DefaultDirName={autopf}\PROVENYXIS
DefaultGroupName=PROVENYXIS
DisableProgramGroupPage=yes
OutputDir=..\dist\installer
OutputBaseFilename=PROVENYXIS-{#MyAppVersion}-windows-x64-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
Uninstallable=yes
ArchitecturesInstallIn64BitMode=x64
CloseApplications=yes
RestartApplications=no

[Files]
Source: "..\dist\PROVENYXIS.exe"; DestDir: "{app}"; Flags: ignoreversion

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Icons]
Name: "{autoprograms}\PROVENYXIS"; Filename: "{app}\PROVENYXIS.exe"; WorkingDir: "{userappdata}\provenyxis\workspace"
Name: "{autodesktop}\PROVENYXIS"; Filename: "{app}\PROVENYXIS.exe"; WorkingDir: "{userappdata}\provenyxis\workspace"; Tasks: desktopicon

[Run]
Filename: "{app}\PROVENYXIS.exe"; Description: "Launch PROVENYXIS"; Flags: nowait postinstall skipifsilent
