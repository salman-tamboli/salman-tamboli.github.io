<#
    Installs DriverPilot as a normal Windows app:
      * copies it to C:\Program Files\DriverPilot (only administrators can change files there)
      * adds Start menu and Desktop shortcuts that open it as administrator
      * adds an entry to Settings > Apps > Installed apps, so you can uninstall it
    Run Install.cmd rather than this file directly.
#>

$ErrorActionPreference = 'Stop'

$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"")
    exit
}

Add-Type -AssemblyName PresentationFramework

$source  = $PSScriptRoot
$dest    = Join-Path $env:ProgramFiles 'DriverPilot'
$files   = 'DriverPilot.ps1', 'Uninstall-DriverPilot.ps1', 'DriverPilot.ico', 'README.md'
$psExe   = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$appArgs = "-NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File `"$dest\DriverPilot.ps1`""

function New-AdminShortcut([string]$Path) {
    $shell = New-Object -ComObject WScript.Shell
    $lnk = $shell.CreateShortcut($Path)
    $lnk.TargetPath       = $psExe
    $lnk.Arguments        = $appArgs
    $lnk.WorkingDirectory = $dest
    $lnk.IconLocation     = "$dest\DriverPilot.ico,0"
    $lnk.Description      = 'Scan, update, back up and restore Windows drivers'
    $lnk.WindowStyle      = 7   # start minimised so no console window flashes
    $lnk.Save()
    # Tick "Run as administrator" on the shortcut (flag 0x20 at byte 0x15 of the .lnk file)
    $bytes = [IO.File]::ReadAllBytes($Path)
    $bytes[0x15] = $bytes[0x15] -bor 0x20
    [IO.File]::WriteAllBytes($Path, $bytes)
}

try {
    foreach ($f in $files) {
        if (-not (Test-Path -LiteralPath (Join-Path $source $f))) { throw "Missing file next to the installer: $f" }
    }
    $version = '1.0.0'
    $m = Select-String -Path (Join-Path $source 'DriverPilot.ps1') -Pattern "^\`$AppVersion = '([^']+)'" | Select-Object -First 1
    if ($m) { $version = $m.Matches[0].Groups[1].Value }

    # Program Files is admin-only, but make sure nobody left a folder link in our place.
    if (Test-Path -LiteralPath $dest) {
        $item = Get-Item -LiteralPath $dest -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "$dest is a folder link, not a normal folder. Remove it and run the installer again."
        }
    } else {
        New-Item -ItemType Directory -Path $dest | Out-Null
    }

    foreach ($f in $files) {
        $target = Join-Path $dest $f
        Copy-Item -LiteralPath (Join-Path $source $f) -Destination $target -Force
        Unblock-File -LiteralPath $target
    }

    $startMenu = Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Programs\DriverPilot.lnk'
    $desktop   = Join-Path ([Environment]::GetFolderPath('CommonDesktopDirectory')) 'DriverPilot.lnk'
    New-AdminShortcut $startMenu
    New-AdminShortcut $desktop

    $key = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\DriverPilot'
    New-Item -Path $key -Force | Out-Null
    $values = @{
        DisplayName     = 'DriverPilot'
        DisplayVersion  = $version
        Publisher       = 'DriverPilot'
        DisplayIcon     = "$dest\DriverPilot.ico"
        InstallLocation = $dest
        UninstallString = "`"$psExe`" -NoProfile -ExecutionPolicy Bypass -File `"$dest\Uninstall-DriverPilot.ps1`""
        InstallDate     = (Get-Date).ToString('yyyyMMdd')
    }
    foreach ($k in $values.Keys) { New-ItemProperty -Path $key -Name $k -Value $values[$k] -PropertyType String -Force | Out-Null }
    New-ItemProperty -Path $key -Name NoModify -Value 1 -PropertyType DWord -Force | Out-Null
    New-ItemProperty -Path $key -Name NoRepair -Value 1 -PropertyType DWord -Force | Out-Null

    # Remove the weekly task that earlier versions could create.
    Unregister-ScheduledTask -TaskName 'DriverPilot weekly check' -Confirm:$false -ErrorAction SilentlyContinue

    $ans = [System.Windows.MessageBox]::Show(
        "DriverPilot $version is installed.`n`nOpen it any time from the Start menu or the Desktop shortcut. It only runs when you open it.`n`nOpen DriverPilot now?",
        'DriverPilot Setup', 'YesNo', 'Information')
    if ($ans -eq 'Yes') {
        Start-Process -FilePath $psExe -WorkingDirectory $dest -ArgumentList $appArgs
    }
} catch {
    [void][System.Windows.MessageBox]::Show("Installation failed:`n`n$($_.Exception.Message)", 'DriverPilot Setup', 'OK', 'Error')
    exit 1
}
