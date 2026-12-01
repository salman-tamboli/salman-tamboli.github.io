# DriverPilot

A free driver scanner and updater for Windows 10 and Windows 11. It installs like a normal
Windows app (Start menu, Desktop shortcut, Installed apps entry) and only runs when you open it.

## What it does

| Feature | How |
|---|---|
| Scan all devices and their drivers | Shows version, date, provider, INF file and signature for every device |
| Find missing or broken drivers | Flags Device Manager problem codes (for example code 28 "driver not installed") |
| Find newer drivers | Searches Microsoft's online Windows Update driver catalog, including *optional* drivers that Windows does not install on its own |
| One-click update | Downloads and installs every ticked driver, one at a time, with a status for each |
| Safety restore point | Creates a System Restore point before installing (can be turned off) |
| No accidental downgrades | Compares each offered driver's version and date with the installed one. Drivers that are older or the same are hidden and never ticked |
| Hide / unhide drivers | Tells Windows Update to stop offering drivers you don't want, and can bring them back |
| Back up drivers | Exports all third-party drivers plus a `device-list.csv` to a folder you choose |
| Restore / install from folder | Installs drivers from a backup or any folder of `.inf` drivers, for example one downloaded from your PC maker |
| History and logs | History tab of every driver installed or hidden, plus a log file per session in `C:\Program Files\DriverPilot\Data` |
| Export report | Saves the device list and available updates as CSV files |
| Activity log | Shows every step and every error |

Ideas borrowed from [Snappy Driver Installer](https://github.com/gtumanyan/SDI): the
newer/older comparison, the ignore list and installing from a driver folder. Ideas borrowed from
[TheCHARIITH/DriverUpdate](https://github.com/TheCHARIITH/DriverUpdate): the history.

All drivers come from Microsoft's Windows Update service, so they are signed and approved for
your hardware. Unlike commercial driver updaters, DriverPilot does not use a third-party driver
database.

## Install (recommended)

1. Download **`DriverPilot-Setup.exe`** (in the `dist` folder).
2. Double-click it. If Windows shows **"Windows protected your PC"**, click **More info**, then
   **Run anyway** (this appears because the setup file is not code-signed).
3. Click **Yes** on the administrator prompt, then **Next** / **Install** / **Finish**.
4. Open **DriverPilot** from the Start menu, Windows search, or the Desktop icon. It asks for
   administrator rights each time, because installing drivers needs them.

Setup installs DriverPilot to `C:\Program Files\DriverPilot`, a folder only administrators can
change, so no other program can tamper with the app it runs as administrator.

To remove it: **Settings > Apps > Installed apps > DriverPilot > Uninstall**. This deletes the app,
its logs and history, but keeps driver backups you saved elsewhere and drivers it installed.

To update to a newer version, run the new `DriverPilot-Setup.exe`; it replaces the old files.

You can check the download is intact with the SHA-256 hash in `DriverPilot-Setup.exe.sha256`:
`Get-FileHash .\DriverPilot-Setup.exe` in PowerShell.

## Using it

1. Click **Scan now**. The Windows Update check can take 1 to 5 minutes.
2. Tick the drivers you want and click **Update selected**. Restart if asked.

DriverPilot never runs in the background or on a schedule. It checks only when you open it.

Tip: run **Back up drivers** once onto a USB stick before making big changes.

## Portable use (without installing)

Double-click `DriverPilot.cmd` inside the folder. It works the same, but logs still go to
`C:\Program Files\DriverPilot\Data`, and DriverPilot warns you if the folder it runs from can be
changed by programs without admin rights. Installing is the safer choice.

## Requirements

- 64-bit Windows 10 (1607 or newer) or Windows 11
- Windows PowerShell 5.1 (built into Windows)
- Administrator rights and an internet connection (for update checks)

## Notes and limits

- Recommended drivers and drivers that fix a missing device are ticked automatically. Optional
  drivers are listed but left unticked.
- If **Create restore point** fails, turn on System Protection: Start, type *Create a restore
  point*, choose drive C:, then **Configure**, then **Turn on system protection**.
- Graphics card makers (NVIDIA, AMD, Intel) often publish newer drivers on their own websites
  than the ones on Windows Update.
- To undo a bad driver, use Device Manager (right-click the device, then **Properties**,
  **Driver**, **Roll Back Driver**) or use the restore point.

## Building the setup yourself

On Linux (or WSL) with `mono-mcs`, `libmono-system-windows-forms4.0-cil` and `nsis` installed, run
`build/build.sh`. It compiles the small `DriverPilot.exe` launcher (`build/Launcher.cs`) and the
installer (`build/installer.nsi`) into `dist/`.
