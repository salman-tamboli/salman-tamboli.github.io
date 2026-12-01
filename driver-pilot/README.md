# DriverPilot

A free driver scanner and updater for Windows 10 and Windows 11. Nothing to install: it is a
PowerShell script with a normal Windows interface.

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
| Weekly check | Optional scheduled task that checks quietly every Monday and pops up only when it finds something |
| History and logs | History tab of every driver installed or hidden, plus a log file per session in `%LOCALAPPDATA%\DriverPilot` |
| Export report | Saves the device list and available updates as CSV files |
| Activity log | Shows every step and every error |

Ideas borrowed from [Snappy Driver Installer](https://github.com/gtumanyan/SDI): the
newer/older comparison, the ignore list and installing from a driver folder. Ideas borrowed from
[TheCHARIITH/DriverUpdate](https://github.com/TheCHARIITH/DriverUpdate): the scheduled check, the
quiet command-line mode and the history.

All drivers come from Microsoft's Windows Update service, so they are signed and approved for
your hardware. Unlike commercial driver updaters, DriverPilot does not use a third-party driver
database.

## How to run

1. Copy the `driver-pilot` folder to the Windows PC (both `DriverPilot.cmd` and `DriverPilot.ps1`).
2. If you downloaded it from the internet, right-click each file, choose **Properties**, tick
   **Unblock** and click **OK**.
3. Double-click **`DriverPilot.cmd`** and click **Yes** on the administrator prompt.
4. Click **Scan now**. The Windows Update check can take 1 to 5 minutes.
5. Tick the drivers you want and click **Update selected**. Restart if asked.

Tip: run **Back up drivers** once onto a USB stick before making big changes.

## Requirements

- Windows 10 (1607 or newer) or Windows 11
- Windows PowerShell 5.1 (built into Windows)
- Administrator rights and an internet connection (for update checks)

## Command line

```
powershell -ExecutionPolicy Bypass -File DriverPilot.ps1             # open the app
powershell -ExecutionPolicy Bypass -File DriverPilot.ps1 -CheckOnly  # quiet check, pop-up only if something is found
```

The weekly check runs `-CheckOnly`. If you move the DriverPilot folder, untick and re-tick
**Check weekly** so the scheduled task points to the new place.

## Notes and limits

- Recommended drivers and drivers that fix a missing device are ticked automatically. Optional
  drivers are listed but left unticked.
- If **Create restore point** fails, turn on System Protection: Start, type *Create a restore
  point*, choose drive C:, then **Configure**, then **Turn on system protection**.
- Graphics card makers (NVIDIA, AMD, Intel) often publish newer drivers on their own websites
  than the ones on Windows Update.
- To undo a bad driver, use Device Manager (right-click the device, then **Properties**,
  **Driver**, **Roll Back Driver**) or use the restore point.
