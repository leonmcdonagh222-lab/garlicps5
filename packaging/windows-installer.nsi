; GarlicPS5 per-user Windows installer (NSIS)
; Build from the project root after PyInstaller created dist\GarlicPS5.exe:
;   makensis packaging\windows-installer.nsi

Unicode true

; NSIS runs from the script folder, so the project root is one level up.
!define ROOT ".."
!define APP_NAME "GarlicPS5"
!define APP_VERSION "1.0.0"
!define APP_PUBLISHER "GarlicPS5"
!define APP_EXE "GarlicPS5.exe"
!define APP_REG "Software\Microsoft\Windows\CurrentVersion\Uninstall\GarlicPS5"
!define APP_DIR "$LOCALAPPDATA\Programs\GarlicPS5"

Name "${APP_NAME} ${APP_VERSION}"
OutFile "${ROOT}\release\GarlicPS5-Setup-${APP_VERSION}.exe"
InstallDir "${APP_DIR}"
InstallDirRegKey HKCU "${APP_REG}" "InstallLocation"
RequestExecutionLevel user
SetCompressor /SOLID lzma
Icon "${ROOT}\packaging\icon.ico"
UninstallIcon "${ROOT}\packaging\icon.ico"

VIProductVersion "1.0.0.0"
VIAddVersionKey "ProductName" "${APP_NAME}"
VIAddVersionKey "ProductVersion" "${APP_VERSION}"
VIAddVersionKey "FileDescription" "GarlicPS5 installer"
VIAddVersionKey "CompanyName" "${APP_PUBLISHER}"
VIAddVersionKey "LegalCopyright" "GPL-3.0"

Page directory
Page instfiles

UninstPage uninstConfirm
UninstPage instfiles

Section "Install"
    SetOutPath "$INSTDIR"
    File "${ROOT}\dist\${APP_EXE}"

    CreateShortCut "$DESKTOP\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_EXE}" 0
    CreateDirectory "$SMPROGRAMS\${APP_NAME}"
    CreateShortCut "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_EXE}" 0
    CreateShortCut "$SMPROGRAMS\${APP_NAME}\Uninstall ${APP_NAME}.lnk" "$INSTDIR\uninstall.exe"

    WriteUninstaller "$INSTDIR\uninstall.exe"

    WriteRegStr HKCU "${APP_REG}" "DisplayName" "${APP_NAME}"
    WriteRegStr HKCU "${APP_REG}" "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKCU "${APP_REG}" "Publisher" "${APP_PUBLISHER}"
    WriteRegStr HKCU "${APP_REG}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${APP_REG}" "DisplayIcon" "$INSTDIR\${APP_EXE}"
    WriteRegStr HKCU "${APP_REG}" "UninstallString" "$\"$INSTDIR\uninstall.exe$\""
    WriteRegStr HKCU "${APP_REG}" "QuietUninstallString" "$\"$INSTDIR\uninstall.exe$\" /S"
    WriteRegDWORD HKCU "${APP_REG}" "NoModify" 1
    WriteRegDWORD HKCU "${APP_REG}" "NoRepair" 1
    WriteRegDWORD HKCU "${APP_REG}" "EstimatedSize" 40000
SectionEnd

Section "Uninstall"
    Delete "$DESKTOP\${APP_NAME}.lnk"
    Delete "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk"
    Delete "$SMPROGRAMS\${APP_NAME}\Uninstall ${APP_NAME}.lnk"
    RMDir "$SMPROGRAMS\${APP_NAME}"

    Delete "$INSTDIR\${APP_EXE}"
    Delete "$INSTDIR\uninstall.exe"
    RMDir "$INSTDIR"

    DeleteRegKey HKCU "${APP_REG}"
SectionEnd
