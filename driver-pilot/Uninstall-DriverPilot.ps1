<#
    Removes DriverPilot: shortcuts, the Installed apps entry, and C:\Program Files\DriverPilot
    (including its logs and history). Driver backups you saved elsewhere are not touched,
    and drivers DriverPilot installed stay installed.
    Run it from Settings > Apps > Installed apps > DriverPilot > Uninstall.
#>

$ErrorActionPreference = 'Stop'

$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"")
    exit
}

Add-Type -AssemblyName PresentationFramework

$dest = Join-Path $env:ProgramFiles 'DriverPilot'

$ans = [System.Windows.MessageBox]::Show(
    "Remove DriverPilot from this PC?`n`nIts logs and history are deleted too. Driver backups you saved elsewhere and drivers it installed are kept.",
    'Uninstall DriverPilot', 'YesNo', 'Question')
if ($ans -ne 'Yes') { exit }

try {
    $startMenu = Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Programs\DriverPilot.lnk'
    $desktop   = Join-Path ([Environment]::GetFolderPath('CommonDesktopDirectory')) 'DriverPilot.lnk'
    Remove-Item -LiteralPath $startMenu, $desktop -Force -ErrorAction SilentlyContinue
    Remove-Item -Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\DriverPilot' -Recurse -Force -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName 'DriverPilot weekly check' -Confirm:$false -ErrorAction SilentlyContinue

    # This script lives inside the folder, so delete the folder a few seconds after it exits.
    if ((Test-Path -LiteralPath $dest) -and -not ((Get-Item -LiteralPath $dest -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\cmd.exe') -WindowStyle Hidden -WorkingDirectory $env:SystemRoot `
            -ArgumentList "/c timeout /t 3 /nobreak >nul & rmdir /s /q `"$dest`""
    }
    [void][System.Windows.MessageBox]::Show('DriverPilot has been removed.', 'Uninstall DriverPilot', 'OK', 'Information')
} catch {
    [void][System.Windows.MessageBox]::Show("Uninstall failed:`n`n$($_.Exception.Message)", 'Uninstall DriverPilot', 'OK', 'Error')
    exit 1
}
