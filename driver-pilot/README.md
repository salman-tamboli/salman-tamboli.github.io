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
| Back up drivers | Exports all third-party drivers plus a `device-list.csv` to a folder you choose |
| Restore drivers | Reinstalls drivers from a backup folder (useful after reinstalling Windows) |
| Activity log | Shows every step and every error |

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

## Notes and limits

- Recommended drivers and drivers that fix a missing device are ticked automatically. Optional
  drivers are listed but left unticked.
- If **Create restore point** fails, turn on System Protection: Start, type *Create a restore
  point*, choose drive C:, then **Configure**, then **Turn on system protection**.
- Graphics card makers (NVIDIA, AMD, Intel) often publish newer drivers on their own websites
  than the ones on Windows Update.
- To undo a bad driver, use Device Manager (right-click the device, then **Properties**,
  **Driver**, **Roll Back Driver**) or use the restore point.
