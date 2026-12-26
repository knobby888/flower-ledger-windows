# Flower Ledger for Windows — V1 build kit

A private Windows desktop edition of the existing Flower Ledger Raspberry Pi application. This is a separate source project; no code or database on the Pi is changed.

## Requirements

- Windows 10 or 11, 64-bit, Microsoft Edge installed.
- For building or running from source: free Python 3.12 (64-bit) from https://www.python.org/downloads/ with the Python launcher installed.
- Internet access only for downloading Python and first-time build dependencies. The ledger app itself uses a private loopback connection and never needs an internet server, cloud account, Docker or Raspberry Pi. Edge is used only as a dedicated address-bar-free app window; Windows/Edge may perform their own ordinary background activity.

## First launch (no EXE build required)

1. Extract the entire ZIP into a permanent folder, such as Documents\FlowerLedger.
2. Install Python 3.12 if you do not already have it.
3. Double-click **Run Flower Ledger.cmd**. It installs dependencies into a private virtual environment on the first run, then opens the app window. After setup, it works offline.

## Build the standalone Windows program

Double-click **Build Flower Ledger.cmd**. The build downloads free Python dependencies and PyInstaller, then creates:

    dist\Flower Ledger\Flower Ledger.exe

Run the executable. Keep the entire **Flower Ledger** directory together (including _internal). You can copy that directory to another 64-bit Windows 10/11 computer with Edge; the target PC does not need Python. The executable is unsigned, so Windows may display a SmartScreen warning; only run a build you created from this trusted source. Windows compiler/signing and real Windows window behaviour have not yet been tested by the author in this Linux environment.

To make desktop and Start menu shortcuts, run **Create Shortcuts.cmd** after building. Make the shortcuts only after placing the project in its permanent location.

## Transfer the existing Pi ledger

1. On the existing Flower Ledger web page, go to **NFC & backups → Backup & restore → Download current database**. Keep the downloaded .db file in a safe location.
2. Launch Flower Ledger on Windows.
3. Open **Settings & backups → Restore a database**. Choose the .db file, preview its contents, and confirm the restore.
4. Compare remaining stock, transaction history, cycle dates and lifetime totals against the existing Pi. Do not delete the Pi copy until verified.

The new app uses exactly the existing database schema and restore validation, retains historical tag records and scan history, and does not require the scan key. Pending phone scans are discarded by restore. The app does not sync to the Pi or any other computer; changes to each independent ledger do not merge. No user database or private spreadsheet is included in this source kit.

## Features

- Stock overview, container details, restock, purchase prices and manual 0.5g/1g stock deductions.
- Measured stock corrections, undo and redo with full transaction history.
- 28-day delivery cycle, live countdown, financial reports, lifetime usage and cost.
- Excel import, CSV downloads, compatible SQLite backup and restore, and local or selected-folder backup schedules.
- Dark/light themes, manual-only operation (no active NFC scanner, phone scanning endpoint or kiosk).

## Backups and privacy

Records are under %LOCALAPPDATA%\FlowerLedger\data. Backups and daily CSV copies are inside this directory, independent of the executable. Copying/replacing the application does not replace records.

In **Settings & backups**, select internal, selected folder, or both. Enter the absolute path of an **existing folder**, e.g. E:\Backups. The app creates a FlowerLedger subfolder there. Choose the folder in File Explorer first and copy its path. The app checks the selected volume identity; if a USB drive disappears or is replaced, it reports failure and retries, rather than silently falling back to another volume. After a drive-letter change, select its new path. Scheduled backups run while the app is open and catch up once on the next launch or reconnect. Restore always saves an internal safety database. Scheduled retention does not delete database transactions or manual and safety copies. Backups contain private records; do not upload them to GitHub.

The app's private server listens only on 127.0.0.1 with a random port and launch-session key. It is not reachable over the LAN. No external API or cloud storage is used by the ledger. Only one launcher instance can run at a time. Close the app window or choose **Exit Flower Ledger** at the bottom of the dashboard. The Windows user account controls access to the local data, which is not encrypted by the app.

## Developer testing

Linux: `python -m unittest -q test_tracker.py test_desktop.py` and `node --test test_live.js`.
Windows: run `.venv\Scripts\python.exe -m unittest -v test_desktop.py` after installing the requirements. The older Linux regression suite includes Raspberry Pi mount/NFC tests and is not intended for Windows.
