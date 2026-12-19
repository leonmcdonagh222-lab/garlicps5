@echo off
rem Launch Josiah Saves desktop app from source on Windows.
cd /d "%~dp0\.."
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" desktop.py %*
) else (
  py -3 desktop.py %*
)
