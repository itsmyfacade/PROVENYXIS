; PROVENYXIS zero-cost Windows installer.
; The installer is per-user and never removes the user's workspace.
Unicode true
RequestExecutionLevel user

!ifndef APP_VERSION
  !define APP_VERSION "0.1.0.0"
!endif
!ifndef APP_DISPLAY_VERSION
  !define APP_DISPLAY_VERSION "0.1.0-preview.0"
!endif

InstallDir "$LOCALAPPDATA\Programs\PROVENYXIS"
InstallDirRegKey HKCU "Software\PROVENYXIS" "InstallDir"
OutFile "..\dist\installer\PROVENYXIS-${APP_DISPLAY_VERSION}-windows-x64-setup.exe"
Name "PROVENYXIS"
Caption "PROVENYXIS ${APP_DISPLAY_VERSION}"
BrandingText "PROVENYXIS"
VIProductVersion "${APP_VERSION}"
VIAddVersionKey /LANG=1033 "ProductName" "PROVENYXIS"
VIAddVersionKey /LANG=1033 "CompanyName" "PROVENYXIS"
VIAddVersionKey /LANG=1033 "FileDescription" "PROVENYXIS Evidence Retrieval"
VIAddVersionKey /LANG=1033 "FileVersion" "${APP_DISPLAY_VERSION}"
VIAddVersionKey /LANG=1033 "LegalCopyright" "Copyright (C) 2026 Oneidy Constanza-Garcia"
SetCompressor /SOLID lzma
RequestExecutionLevel user

Page directory
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles

Section "PROVENYXIS" SEC_MAIN
  SetOutPath "$INSTDIR"
  File "..\dist\PROVENYXIS.exe"
  WriteRegStr HKCU "Software\PROVENYXIS" "InstallDir" "$INSTDIR"
  WriteUninstaller "$INSTDIR\Uninstall PROVENYXIS.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PROVENYXIS" "DisplayName" "PROVENYXIS"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PROVENYXIS" "DisplayVersion" "${APP_DISPLAY_VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PROVENYXIS" "Publisher" "PROVENYXIS"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PROVENYXIS" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PROVENYXIS" "UninstallString" "$INSTDIR\Uninstall PROVENYXIS.exe"
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PROVENYXIS" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PROVENYXIS" "NoRepair" 1
  CreateDirectory "$SMPROGRAMS\PROVENYXIS"
  CreateShortCut "$SMPROGRAMS\PROVENYXIS\PROVENYXIS.lnk" "$INSTDIR\PROVENYXIS.exe" "" "$INSTDIR\PROVENYXIS.exe" 0
  CreateShortCut "$DESKTOP\PROVENYXIS.lnk" "$INSTDIR\PROVENYXIS.exe" "" "$INSTDIR\PROVENYXIS.exe" 0
SectionEnd

Section "Uninstall"
  Delete "$SMPROGRAMS\PROVENYXIS\PROVENYXIS.lnk"
  RMDir "$SMPROGRAMS\PROVENYXIS"
  Delete "$DESKTOP\PROVENYXIS.lnk"
  Delete "$INSTDIR\PROVENYXIS.exe"
  Delete "$INSTDIR\Uninstall PROVENYXIS.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "Software\PROVENYXIS"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PROVENYXIS"
SectionEnd
