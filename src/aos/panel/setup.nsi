Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"
Name "AccessiMind OS 1.7.6"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\AccessiMind OS"
ShowInstDetails show
!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\AccessiMindOS.exe"
!define MUI_FINISHPAGE_RUN_TEXT "$(StartCheck)"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Turkish"
LangString StartCheck ${LANG_TURKISH} "AccessiMind OS’u aç ve WSL 2 gereksinimlerini denetle"
LangString StartCheck ${LANG_ENGLISH} "Open AccessiMind OS and check WSL 2 requirements"
LangString Missing ${LANG_TURKISH} "Kurulum için ${PORTABLE} dosyasını kurulum programının yanına koyun."
LangString Missing ${LANG_ENGLISH} "Keep ${PORTABLE} next to the installer."
LangString Failed ${LANG_TURKISH} "Kurulum tamamlanamadı. ZIP bütünlüğünü ve boş alanı kontrol edin. Önceki kurulumu Windows ayarlarından kaldırın. Linux diski ve kişisel dosyalar korunur."
LangString Failed ${LANG_ENGLISH} "Installation failed. Check ZIP integrity and free space. Remove any previous installation in Windows Settings. Your Linux disk and personal files are kept."
LangString Busy ${LANG_TURKISH} "Önce kurulu AccessiMind OS panelini kapatın."
LangString Busy ${LANG_ENGLISH} "Close the installed AccessiMind OS panel first."
LangString Progress ${LANG_TURKISH} "Sistem doğrulanıyor ve hazırlanıyor. Bu işlem birkaç dakika sürebilir."
LangString Progress ${LANG_ENGLISH} "Verifying and preparing the system. This may take a few minutes."
LangString Need64 ${LANG_TURKISH} "64 bit Windows gerekiyor."
LangString Need64 ${LANG_ENGLISH} "64-bit Windows is required."
!define ARP "Software\Microsoft\Windows\CurrentVersion\Uninstall\AccessiMindOS15"
Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "$(Need64)" /SD IDOK
    Abort
  ${EndIf}
  IfFileExists "$EXEDIR\${PORTABLE}" found
  MessageBox MB_OK|MB_ICONSTOP "$(Missing)" /SD IDOK
  Abort
  found:
FunctionEnd
Section
  SetShellVarContext current
  InitPluginsDir
  SetOutPath "$PLUGINSDIR"
  File "${STAGE}\expand.ps1"
  DetailPrint "$(Progress)"
  nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "$PLUGINSDIR\expand.ps1" -Archive "$EXEDIR\${PORTABLE}" -Destination "$INSTDIR"'
  Pop $0
  StrCmp $0 "0" ok
  MessageBox MB_OK|MB_ICONSTOP "$(Failed)" /SD IDOK
  Abort
  ok:
  SetOutPath "$INSTDIR"
  SetOverwrite on
  File "${STAGE}\Installed\files\AccessiMindOS.exe"
!ifndef PUBLIC_RELEASE
  File "${STAGE}\Installed\files\IbmHost.exe"
!endif
  File "${STAGE}\Installed\files\OllamaBridge.exe"
  File "${STAGE}\Installed\files\Start.ps1"
  SetOutPath "$INSTDIR\Chrome"
  File "${STAGE}\Installed\files\Chrome\Chrome.ps1"
  SetOutPath "$INSTDIR"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\AccessiMind OS.lnk" "$INSTDIR\AccessiMindOS.exe"
  WriteRegStr HKCU "${ARP}" "DisplayName" "AccessiMind OS"
  WriteRegStr HKCU "${ARP}" "DisplayVersion" "1.7.6"
  WriteRegStr HKCU "${ARP}" "DisplayIcon" "$INSTDIR\AccessiMindOS.exe"
  WriteRegStr HKCU "${ARP}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  WriteRegDWORD HKCU "${ARP}" "NoModify" 1
  WriteRegDWORD HKCU "${ARP}" "NoRepair" 1
SectionEnd
Section "Uninstall"
  SetShellVarContext current
  StrCmp $INSTDIR "$LOCALAPPDATA\Programs\AccessiMind OS" +2
  Abort
  ClearErrors
  Delete "$INSTDIR\AccessiMindOS.exe"
  IfErrors 0 +3
  MessageBox MB_OK|MB_ICONSTOP "$(Busy)" /SD IDOK
  Abort
  !include "${STAGE}\delete.nsh"
  RMDir "$INSTDIR\Legal"
  RMDir "$INSTDIR\Chrome"
  Delete "$SMPROGRAMS\AccessiMind OS.lnk"
  DeleteRegKey HKCU "${ARP}"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
