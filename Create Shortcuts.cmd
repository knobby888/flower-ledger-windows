@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\Flower Ledger\Flower Ledger.exe" (
  echo Build Flower Ledger first.
  pause
  exit /b 1
)
powershell -NoProfile -Command "$exe=(Resolve-Path 'dist\Flower Ledger\Flower Ledger.exe').Path; $w=New-Object -ComObject WScript.Shell; foreach($folder in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){$shortcut=$w.CreateShortcut((Join-Path $folder 'Flower Ledger.lnk')); $shortcut.TargetPath=$exe; $shortcut.WorkingDirectory=(Split-Path $exe); $shortcut.Save()}"
if errorlevel 1 (echo Shortcut creation failed.) else (echo Desktop and Start menu shortcuts created.)
pause
