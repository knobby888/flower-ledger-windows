@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 goto pythonmissing
)
if not exist ".venv\flower-ready" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
  type nul > ".venv\flower-ready"
)
start "" ".venv\Scripts\pythonw.exe" "%~dp0desktop.py"
exit /b 0
:pythonmissing
echo Install free Python 3.12 for Windows from https://www.python.org/downloads/ then run this again.
pause
exit /b 1
:failed
echo Installation failed. Check the message above and your internet connection.
pause
exit /b 1
