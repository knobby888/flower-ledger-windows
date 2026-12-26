@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 goto pythonmissing
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt PyInstaller==6.17.0
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --onedir --name "Flower Ledger" --add-data "templates;templates" --add-data "static;static" --collect-all tzdata desktop.py
if errorlevel 1 goto failed
echo.
echo Build ready: dist\Flower Ledger\Flower Ledger.exe
echo Keep the entire folder together. You can move it to another Windows PC.
pause
exit /b 0
:pythonmissing
echo Install free Python 3.12 for Windows from https://www.python.org/downloads/ then run this again.
pause
exit /b 1
:failed
echo Build failed. See the error above.
pause
exit /b 1
