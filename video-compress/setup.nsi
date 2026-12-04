Unicode true
!include "MUI2.nsh"
Name "Video Compressor"
OutFile "VideoCompressorSetup.exe"
InstallDir "$LOCALAPPDATA\Programs\VideoCompressor"
RequestExecutionLevel user
SetCompressor /SOLID lzma
!define MUI_FINISHPAGE_RUN "$INSTDIR\VideoCompressor.exe"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\VideoCompressor"
Section
  SetOutPath "$INSTDIR"
  File VideoCompressor.exe
  File ffmpeg.exe
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\Video Compressor.lnk" "$INSTDIR\VideoCompressor.exe"
  CreateShortcut "$SMPROGRAMS\Video Compressor.lnk" "$INSTDIR\VideoCompressor.exe"
  WriteRegStr HKCU "${KEY}" "DisplayName" "Video Compressor"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
SectionEnd
Section "Uninstall"
  Delete "$INSTDIR\VideoCompressor.exe"
  Delete "$INSTDIR\ffmpeg.exe"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$DESKTOP\Video Compressor.lnk"
  Delete "$SMPROGRAMS\Video Compressor.lnk"
  DeleteRegKey HKCU "${KEY}"
SectionEnd
