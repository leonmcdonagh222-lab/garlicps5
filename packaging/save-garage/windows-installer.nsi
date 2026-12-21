; JOSIAH SAVE EDITOR custom per-user Windows installer (NSIS) for JOSIAHMODZ7
; Build from the project root after the portable files are in stage\SaveGarage:
;   makensis packaging\save-garage\windows-installer.nsi

Unicode true

!define ROOT "..\.."
!define APP_NAME "JOSIAH SAVE EDITOR"
!define APP_VERSION "1.69.0"
!define APP_PUBLISHER "JOSIAHMODZ7"
!define APP_REG "Software\Microsoft\Windows\CurrentVersion\Uninstall\SaveGarageJosiah"
!define APP_DIR "$LOCALAPPDATA\Programs\SaveGarage"
!define STAGE "${ROOT}\stage\SaveGarage"
!define ICON "${ROOT}\packaging\save-garage\icon.ico"

Name "${APP_NAME} ${APP_VERSION}"
OutFile "${ROOT}\release\SaveGarage-Setup-${APP_VERSION}.exe"
InstallDir "${APP_DIR}"
InstallDirRegKey HKCU "${APP_REG}" "InstallLocation"
RequestExecutionLevel user
SetCompressor /SOLID lzma
Icon "${ICON}"
UninstallIcon "${ICON}"

VIProductVersion "1.69.0.0"
VIAddVersionKey "ProductName" "${APP_NAME}"
VIAddVersionKey "ProductVersion" "${APP_VERSION}"
VIAddVersionKey "FileDescription" "JOSIAH SAVE EDITOR installer for JOSIAHMODZ7"
VIAddVersionKey "CompanyName" "${APP_PUBLISHER}"
VIAddVersionKey "LegalCopyright" "GPL-3.0"

Page directory
Page instfiles

UninstPage uninstConfirm
UninstPage instfiles

Section "Install"
    SetOutPath "$INSTDIR"
    File /r "${STAGE}\*.*"
    File "${ICON}"

    CreateShortCut "$DESKTOP\JOSIAH SAVE EDITOR.lnk" "$INSTDIR\Open JOSIAH SAVE EDITOR.vbs" "" "$INSTDIR\icon.ico" 0
    CreateDirectory "$SMPROGRAMS\JOSIAH SAVE EDITOR"
    CreateShortCut "$SMPROGRAMS\JOSIAH SAVE EDITOR\JOSIAH SAVE EDITOR.lnk" "$INSTDIR\Open JOSIAH SAVE EDITOR.vbs" "" "$INSTDIR\icon.ico" 0
    CreateShortCut "$SMPROGRAMS\JOSIAH SAVE EDITOR\Uninstall JOSIAH SAVE EDITOR.lnk" "$INSTDIR\uninstall.exe"

    WriteUninstaller "$INSTDIR\uninstall.exe"

    WriteRegStr HKCU "${APP_REG}" "DisplayName" "${APP_NAME}"
    WriteRegStr HKCU "${APP_REG}" "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKCU "${APP_REG}" "Publisher" "${APP_PUBLISHER}"
    WriteRegStr HKCU "${APP_REG}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${APP_REG}" "DisplayIcon" "$INSTDIR\icon.ico"
    WriteRegStr HKCU "${APP_REG}" "UninstallString" "$\"$INSTDIR\uninstall.exe$\""
    WriteRegStr HKCU "${APP_REG}" "QuietUninstallString" "$\"$INSTDIR\uninstall.exe$\" /S"
    WriteRegDWORD HKCU "${APP_REG}" "NoModify" 1
    WriteRegDWORD HKCU "${APP_REG}" "NoRepair" 1
    WriteRegDWORD HKCU "${APP_REG}" "EstimatedSize" 130000
SectionEnd

Section "Uninstall"
    Delete "$DESKTOP\Save Garage.lnk"
    Delete "$DESKTOP\JOSIAH SAVE EDITOR.lnk"
    Delete "$SMPROGRAMS\Save Garage\Save Garage.lnk"
    Delete "$SMPROGRAMS\JOSIAH SAVE EDITOR\JOSIAH SAVE EDITOR.lnk"
    Delete "$SMPROGRAMS\Save Garage\Uninstall Save Garage.lnk"
    Delete "$SMPROGRAMS\JOSIAH SAVE EDITOR\Uninstall JOSIAH SAVE EDITOR.lnk"
    RMDir "$SMPROGRAMS\Save Garage"
    RMDir "$SMPROGRAMS\JOSIAH SAVE EDITOR"

    RMDir /r "$INSTDIR"

    DeleteRegKey HKCU "${APP_REG}"
SectionEnd
