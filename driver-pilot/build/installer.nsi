; DriverPilot setup - builds DriverPilot-Setup.exe
; Build: run build/build.sh (needs makensis and mcs)

Unicode true
!include "MUI2.nsh"
!include "x64.nsh"

!ifndef VERSION
  !define VERSION "1.3.0"
!endif
!define APPNAME "DriverPilot"
!define UNINSTKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\DriverPilot"

Name "${APPNAME} ${VERSION}"
OutFile "..\dist\DriverPilot-Setup.exe"
InstallDir "$PROGRAMFILES64\DriverPilot"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
BrandingText "${APPNAME} ${VERSION}"

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${APPNAME}"
VIAddVersionKey "FileDescription" "${APPNAME} Setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Free to use"

!define MUI_ICON "..\DriverPilot.ico"
!define MUI_UNICON "..\DriverPilot.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TEXT "This will install ${APPNAME} ${VERSION} on your PC.$\r$\n$\r$\n${APPNAME} scans your devices, finds newer drivers from Windows Update, installs them, and backs up and restores drivers.$\r$\n$\r$\nIt only runs when you open it. Nothing runs in the background."
!define MUI_FINISHPAGE_RUN "$INSTDIR\DriverPilot.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Open DriverPilot now"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "DriverPilot needs 64-bit Windows 10 or 11."
    Abort
  ${EndIf}
  SetRegView 64
FunctionEnd

Section "Install"
  SetShellVarContext all
  SetOutPath "$INSTDIR"
  File "..\dist\DriverPilot.exe"
  File "..\DriverPilot.ps1"
  File "..\DriverPilot.ico"
  File "..\README.md"

  ; Clean up files and the weekly task left by older versions
  Delete "$INSTDIR\Uninstall-DriverPilot.ps1"
  nsExec::Exec 'schtasks.exe /Delete /TN "DriverPilot weekly check" /F'
  Pop $0

  CreateShortcut "$SMPROGRAMS\DriverPilot.lnk" "$INSTDIR\DriverPilot.exe" "" "$INSTDIR\DriverPilot.exe" 0 SW_SHOWNORMAL "" "Scan, update, back up and restore drivers"
  CreateShortcut "$DESKTOP\DriverPilot.lnk" "$INSTDIR\DriverPilot.exe" "" "$INSTDIR\DriverPilot.exe" 0 SW_SHOWNORMAL "" "Scan, update, back up and restore drivers"

  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "${UNINSTKEY}" "Publisher" "${APPNAME}"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayIcon" "$INSTDIR\DriverPilot.exe"
  WriteRegStr HKLM "${UNINSTKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${UNINSTKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKLM "${UNINSTKEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKLM "${UNINSTKEY}" "NoModify" 1
  WriteRegDWORD HKLM "${UNINSTKEY}" "NoRepair" 1
  WriteRegDWORD HKLM "${UNINSTKEY}" "EstimatedSize" 200
SectionEnd

Section "Uninstall"
  SetShellVarContext all
  SetRegView 64
  Delete "$SMPROGRAMS\DriverPilot.lnk"
  Delete "$DESKTOP\DriverPilot.lnk"
  nsExec::Exec 'schtasks.exe /Delete /TN "DriverPilot weekly check" /F'
  Pop $0
  ; Removes the app plus its logs and history (Data folder). Driver backups saved elsewhere are kept.
  RMDir /r "$INSTDIR\Data"
  Delete "$INSTDIR\DriverPilot.exe"
  Delete "$INSTDIR\DriverPilot.ps1"
  Delete "$INSTDIR\DriverPilot.ico"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKLM "${UNINSTKEY}"
SectionEnd
