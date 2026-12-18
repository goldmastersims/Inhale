; Inhale Builder's installer (NSIS, made on Linux by packaging/windows/build.sh): the folder it staged, copied for this user
; alone into %LOCALAPPDATA%\Programs\Inhale, with no administrator rights; shortcuts in the Start menu and on the desktop; an
; uninstaller in "Apps & features". The folder is inhale-builder's version folder: the game it builds (builds\default) is
; made there, and the uninstaller asks before it deletes it (and a cache\ there, which a portable setup keeps). Saves and settings are in the
; profile, %APPDATA%\Inhale, and are kept.
;
;   makensis -DSTAGE=<folder> -DVERSION=<name> -DVERNUM=<a.b.c.d> -DOUT=<setup.exe> packaging/windows/inhale.nsi
Unicode true
SetCompressor /SOLID lzma
SetCompressorDictSize 64
RequestExecutionLevel user
ManifestDPIAware true

!define NAME "Inhale Builder"
!define UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\InhaleBuilder"
Name "${NAME}"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\Inhale"
InstallDirRegKey HKCU "${UNINST_KEY}" "InstallLocation"
BrandingText "Inhale ${VERSION}"
VIProductVersion "${VERNUM}"
VIAddVersionKey "ProductName" "${NAME}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "FileDescription" "${NAME} setup"
VIAddVersionKey "LegalCopyright" "GPL-3.0-or-later"

!include "MUI2.nsh"
!define MUI_ICON "${STAGE}\inhale.ico"
!define MUI_UNICON "${STAGE}\inhale.ico"
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Start ${NAME}"
!define MUI_FINISHPAGE_RUN_FUNCTION StartBuilder
!insertmacro MUI_PAGE_LICENSE "${STAGE}\LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; (what the stage holds at its top, and only that is removed: a folder chosen by hand may hold other files.
; tests/test_packaging_scripts.py checks each name is one build.sh stages)
!macro RemoveOurs
  ; (python\ and gui\: the window of earlier versions (packaging/gui, gone), which an update takes away)
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\gui"
  Delete "$INSTDIR\inhale.ico"
  RMDir /r "$INSTDIR\licenses"
  Delete "$INSTDIR\VERSION"
  Delete "$INSTDIR\LICENSE"
  Delete "$INSTDIR\CREDITS.md"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\PROVENANCE.md"
  Delete "$INSTDIR\Inhale.exe"
  Delete "$INSTDIR\recomplauncher.json"
!macroend

Function StartBuilder
  Exec '"$INSTDIR\Inhale.exe" --profile "$APPDATA\Inhale"'
FunctionEnd

Section "Install"
  SetOutPath "$INSTDIR"
  ; (an update: the old version's files go first, so none it no longer has stays behind)
  !insertmacro RemoveOurs
  File /r "${STAGE}\*.*"
  WriteUninstaller "$INSTDIR\uninstall.exe"
  ; (inhale-builder plays RecompLauncher's profile, as the launcher does: the first time, its setup window asks for the game)
  CreateShortcut "$SMPROGRAMS\${NAME}.lnk" "$INSTDIR\Inhale.exe" '--profile "$APPDATA\Inhale"' "$INSTDIR\inhale.ico"
  CreateShortcut "$DESKTOP\${NAME}.lnk" "$INSTDIR\Inhale.exe" '--profile "$APPDATA\Inhale"' "$INSTDIR\inhale.ico"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayName" "${NAME}"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINST_KEY}" "Publisher" "Inhale"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayIcon" "$INSTDIR\inhale.ico"
  WriteRegStr HKCU "${UNINST_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINST_KEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  !insertmacro RemoveOurs
  Delete "$INSTDIR\uninstall.exe"
  Delete "$SMPROGRAMS\${NAME}.lnk"
  Delete "$DESKTOP\${NAME}.lnk"
  Delete "$APPDATA\Inhale\inhale-builder.json"
  ; (inhale-builder's own folders: the game it built and gigabytes of compiled files kept for a quicker next build; the
  ; player chooses. Saves and settings are in %APPDATA%\Inhale and are kept either way)
  IfFileExists "$INSTDIR\builds\*.*" 0 +4
    MessageBox MB_YESNO|MB_ICONQUESTION "Also delete the game this builder made and its build cache ($INSTDIR\builds, $INSTDIR\cache)? Your saves and settings are kept either way." /SD IDNO IDNO +3
    RMDir /r "$INSTDIR\builds"
    RMDir /r "$INSTDIR\cache"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${UNINST_KEY}"
SectionEnd
