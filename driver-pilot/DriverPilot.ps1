<#
    DriverPilot - a free driver scanner / updater for Windows 10 and 11.

    Features
      * Scans every device and its installed driver (version, date, provider, INF).
      * Flags devices with missing or broken drivers (Device Manager error codes).
      * Checks Microsoft's Windows Update driver catalog for newer drivers
        (including "optional" drivers Windows does not install by itself).
      * Downloads and installs the drivers you tick, one by one, with a log.
      * Creates a System Restore point before installing (optional).
      * Backs up all third-party drivers to a folder and restores them later.

    Run DriverPilot.cmd (it asks for administrator rights, which driver
    installation requires).
#>

#region ---- Elevation ---------------------------------------------------------
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    try {
        Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList @(
            '-NoProfile', '-ExecutionPolicy', 'Bypass', '-STA', '-WindowStyle', 'Hidden',
            '-File', "`"$PSCommandPath`""
        )
    } catch {
        Write-Host 'DriverPilot needs administrator rights to install drivers.' -ForegroundColor Yellow
    }
    exit
}
#endregion

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Windows.Forms

#region ---- Row types for the grids -------------------------------------------
if (-not ('DriverPilot.UpdateRow' -as [type])) {
    Add-Type -TypeDefinition @'
using System.ComponentModel;
namespace DriverPilot {
    public class UpdateRow : INotifyPropertyChanged {
        private bool _selected;
        private string _status;
        public bool Selected { get { return _selected; } set { _selected = value; Raise("Selected"); } }
        public string Status { get { return _status; } set { _status = value; Raise("Status"); } }
        public string UpdateID { get; set; }
        public string Device { get; set; }
        public string DeviceClass { get; set; }
        public string CurrentVersion { get; set; }
        public string CurrentDate { get; set; }
        public string NewDriver { get; set; }
        public string NewDate { get; set; }
        public string Manufacturer { get; set; }
        public string Size { get; set; }
        public string Kind { get; set; }
        public event PropertyChangedEventHandler PropertyChanged;
        private void Raise(string name) {
            PropertyChangedEventHandler h = PropertyChanged;
            if (h != null) h(this, new PropertyChangedEventArgs(name));
        }
    }
    public class DeviceRow {
        public string Name { get; set; }
        public string DeviceClass { get; set; }
        public string Manufacturer { get; set; }
        public string DriverVersion { get; set; }
        public string DriverDate { get; set; }
        public string Provider { get; set; }
        public string InfName { get; set; }
        public string Signed { get; set; }
        public string Status { get; set; }
        public string DeviceID { get; set; }
        public bool HasProblem { get; set; }
    }
}
'@
}
#endregion

#region ---- Background worker -------------------------------------------------
# All slow work (WMI, Windows Update, pnputil) runs in one dedicated background
# runspace so the window never freezes. ReuseThread keeps the Windows Update COM
# objects on one thread between "check" and "install".
$Sync = [hashtable]::Synchronized(@{
    Log     = New-Object 'System.Collections.Concurrent.ConcurrentQueue[string]'
    Updates = @{}
    Cancel  = $false
})

$Worker = [runspacefactory]::CreateRunspace()
$Worker.ApartmentState = 'STA'
$Worker.ThreadOptions  = 'ReuseThread'
$Worker.Open()
$Worker.SessionStateProxy.SetVariable('Sync', $Sync)

$WorkerInit = {
    $ErrorActionPreference = 'Stop'

    function Write-PilotLog([string]$Message) {
        $Sync.Log.Enqueue(('[{0:HH:mm:ss}] {1}' -f (Get-Date), $Message))
    }

    function Format-PilotDate($Value) {
        if ($null -eq $Value -or "$Value" -eq '') { return '' }
        try {
            if ($Value -is [datetime]) { return $Value.ToString('yyyy-MM-dd') }
            if ("$Value" -match '^\d{8}') {
                return [datetime]::ParseExact("$Value".Substring(0, 8), 'yyyyMMdd', $null).ToString('yyyy-MM-dd')
            }
            return ([datetime]$Value).ToString('yyyy-MM-dd')
        } catch { return "$Value" }
    }

    function Format-PilotSize([double]$Bytes) {
        if ($Bytes -le 0) { return '' }
        if ($Bytes -ge 1GB) { return '{0:N1} GB' -f ($Bytes / 1GB) }
        if ($Bytes -ge 1MB) { return '{0:N1} MB' -f ($Bytes / 1MB) }
        return '{0:N0} KB' -f ($Bytes / 1KB)
    }

    $global:PilotProblemText = @{
        1  = 'Not configured correctly (code 1)'
        3  = 'Driver corrupted or low memory (code 3)'
        10 = 'Device cannot start (code 10)'
        12 = 'Not enough free resources (code 12)'
        14 = 'Restart required (code 14)'
        18 = 'Drivers must be reinstalled (code 18)'
        19 = 'Registry information damaged (code 19)'
        21 = 'Device is being removed (code 21)'
        22 = 'Device is disabled (code 22)'
        24 = 'Device not present or not working (code 24)'
        28 = 'Driver not installed (code 28)'
        29 = 'Disabled by firmware (code 29)'
        31 = 'Windows cannot load the driver (code 31)'
        32 = 'Driver service disabled (code 32)'
        37 = 'Driver failed to initialise (code 37)'
        39 = 'Driver corrupted or missing (code 39)'
        43 = 'Device reported a problem (code 43)'
        45 = 'Device not connected (code 45)'
        48 = 'Driver blocked (code 48)'
        52 = 'Driver signature cannot be verified (code 52)'
    }

    # Returns every present device with its driver details, plus a hardware-ID
    # lookup used to match Windows Update drivers to devices.
    function Get-PilotInventory {
        Write-PilotLog 'Reading installed drivers...'
        $signed = @{}
        foreach ($d in (Get-CimInstance -ClassName Win32_PnPSignedDriver)) {
            if ($d.DeviceID) { $signed[$d.DeviceID] = $d }
        }
        Write-PilotLog 'Reading devices...'
        $entities = Get-CimInstance -ClassName Win32_PnPEntity

        $devices = New-Object System.Collections.Generic.List[object]
        $hwLookup = @{}
        foreach ($e in $entities) {
            if (-not $e.PNPDeviceID) { continue }
            $drv  = $signed[$e.PNPDeviceID]
            $code = [int]$e.ConfigManagerErrorCode
            if ($code -eq 45) { continue }   # device not plugged in right now

            $status = 'OK'
            if ($code -ne 0) {
                $status = $global:PilotProblemText[$code]
                if (-not $status) { $status = "Problem (code $code)" }
            }
            $name = $e.Name
            if (-not $name -and $drv) { $name = $drv.DeviceName }
            if (-not $name) { $name = $e.PNPDeviceID }

            $row = [pscustomobject]@{
                Name          = $name
                DeviceClass   = if ($e.PNPClass) { $e.PNPClass } elseif ($drv) { $drv.DeviceClass } else { '' }
                Manufacturer  = $e.Manufacturer
                DriverVersion = if ($drv) { $drv.DriverVersion } else { '' }
                DriverDate    = if ($drv) { Format-PilotDate $drv.DriverDate } else { '' }
                Provider      = if ($drv) { $drv.DriverProviderName } else { '' }
                InfName       = if ($drv) { $drv.InfName } else { '' }
                Signed        = if ($drv -and $drv.IsSigned) { 'Yes' } elseif ($drv) { 'No' } else { '' }
                Status        = $status
                DeviceID      = $e.PNPDeviceID
                HasProblem    = ($code -ne 0)
            }
            $devices.Add($row)

            $ids = @()
            if ($e.HardwareID)   { $ids += $e.HardwareID }
            if ($e.CompatibleID) { $ids += $e.CompatibleID }
            foreach ($id in $ids) {
                $k = "$id".ToUpperInvariant()
                if (-not $hwLookup.ContainsKey($k)) { $hwLookup[$k] = $row }
            }
        }
        Write-PilotLog ("Found {0} devices, {1} with problems." -f $devices.Count, @($devices | Where-Object HasProblem).Count)
        return [pscustomobject]@{ Devices = $devices; HardwareLookup = $hwLookup }
    }

    function Find-PilotDriverUpdates {
        $inv = Get-PilotInventory

        Write-PilotLog 'Contacting Windows Update for driver updates (this can take a few minutes)...'
        $session = New-Object -ComObject Microsoft.Update.Session
        $session.ClientApplicationID = 'DriverPilot'
        $searcher = $session.CreateUpdateSearcher()
        # 2 = ssWindowsUpdate: always ask Microsoft's online catalog, even on PCs
        # pointed at a company WSUS server.
        $searcher.ServerSelection = 2
        $searcher.Online = $true
        $result = $searcher.Search("IsInstalled=0 and Type='Driver' and IsHidden=0")

        $Sync.Updates = @{}
        $rows = New-Object System.Collections.Generic.List[object]
        foreach ($u in $result.Updates) {
            $id = $u.Identity.UpdateID
            $Sync.Updates[$id] = $u

            $device = $null
            if ($u.DriverHardwareID) { $device = $inv.HardwareLookup["$($u.DriverHardwareID)".ToUpperInvariant()] }

            $rows.Add([pscustomobject]@{
                UpdateID       = $id
                Device         = if ($device) { $device.Name } elseif ($u.DriverModel) { $u.DriverModel } else { $u.Title }
                DeviceClass    = if ($u.DriverClass) { $u.DriverClass } elseif ($device) { $device.DeviceClass } else { '' }
                CurrentVersion = if ($device -and $device.DriverVersion) { $device.DriverVersion } elseif ($device) { 'Not installed' } else { '' }
                CurrentDate    = if ($device) { $device.DriverDate } else { '' }
                NewDriver      = $u.Title
                NewDate        = Format-PilotDate $u.DriverVerDate
                Manufacturer   = $u.DriverManufacturer
                Size           = Format-PilotSize $u.MaxDownloadSize
                Kind           = if ($u.BrowseOnly) { 'Optional' } else { 'Recommended' }
                Missing        = [bool]($device -and $device.HasProblem)
            })
        }
        Write-PilotLog ("Windows Update offers {0} driver update(s)." -f $rows.Count)
        return [pscustomobject]@{ Devices = $inv.Devices; Updates = $rows }
    }

    function New-PilotRestorePoint([string]$Description) {
        $key = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\SystemRestore'
        $old = $null
        try { $old = (Get-ItemProperty -Path $key -Name SystemRestorePointCreationFrequency -ErrorAction SilentlyContinue).SystemRestorePointCreationFrequency } catch {}
        try {
            # Windows normally allows only one restore point per 24 h; lift that briefly.
            Set-ItemProperty -Path $key -Name SystemRestorePointCreationFrequency -Value 0 -Type DWord
            Write-PilotLog 'Creating System Restore point...'
            Checkpoint-Computer -Description $Description -RestorePointType 'MODIFY_SETTINGS'
            Write-PilotLog 'Restore point created.'
            return $true
        } catch {
            Write-PilotLog ("Could not create a restore point: {0}. Turn on System Protection for drive C: (search 'Create a restore point' in Start)." -f $_.Exception.Message)
            return $false
        } finally {
            if ($null -eq $old) { Remove-ItemProperty -Path $key -Name SystemRestorePointCreationFrequency -ErrorAction SilentlyContinue }
            else { Set-ItemProperty -Path $key -Name SystemRestorePointCreationFrequency -Value $old -Type DWord }
        }
    }

    function Install-PilotDriverUpdates([string[]]$UpdateIds, [bool]$RestorePoint) {
        $results = @{}
        if ($RestorePoint) {
            if (-not (New-PilotRestorePoint 'DriverPilot - before driver update')) {
                Write-PilotLog 'Installation cancelled because no restore point could be made. Untick "Create restore point" to install anyway.'
                foreach ($id in $UpdateIds) { $results[$id] = 'Cancelled' }
                return [pscustomobject]@{ Results = $results; RebootRequired = $false }
            }
        }

        $session = New-Object -ComObject Microsoft.Update.Session
        $session.ClientApplicationID = 'DriverPilot'
        $reboot = $false
        $n = 0
        foreach ($id in $UpdateIds) {
            $n++
            if ($Sync.Cancel) { $results[$id] = 'Cancelled'; continue }
            $u = $Sync.Updates[$id]
            if (-not $u) { $results[$id] = 'Not found - check again'; continue }
            Write-PilotLog ("[{0}/{1}] {2}" -f $n, $UpdateIds.Count, $u.Title)
            try {
                if (-not $u.EulaAccepted) { $u.AcceptEula() }
                $coll = New-Object -ComObject Microsoft.Update.UpdateColl
                [void]$coll.Add($u)

                if (-not $u.IsDownloaded) {
                    Write-PilotLog '    downloading...'
                    $dl = $session.CreateUpdateDownloader()
                    $dl.Updates = $coll
                    $dr = $dl.Download()
                    if ($dr.ResultCode -ne 2 -and -not $u.IsDownloaded) {
                        $results[$id] = "Download failed (0x{0:X8})" -f $dr.HResult
                        Write-PilotLog ('    ' + $results[$id]); continue
                    }
                }

                Write-PilotLog '    installing...'
                $inst = $session.CreateUpdateInstaller()
                $inst.Updates = $coll
                $ir = $inst.Install()
                $ur = $ir.GetUpdateResult(0)
                switch ($ur.ResultCode) {
                    2 { $results[$id] = 'Installed' }
                    3 { $results[$id] = 'Installed with errors' }
                    4 { $results[$id] = "Failed (0x{0:X8})" -f $ur.HResult }
                    5 { $results[$id] = 'Aborted' }
                    default { $results[$id] = "Result $($ur.ResultCode)" }
                }
                if ($ur.RebootRequired) { $reboot = $true; $results[$id] += ' - restart needed' }
                Write-PilotLog ('    ' + $results[$id])
            } catch {
                $results[$id] = 'Error: ' + $_.Exception.Message
                Write-PilotLog ('    ' + $results[$id])
            }
        }
        return [pscustomobject]@{ Results = $results; RebootRequired = $reboot }
    }

    function Backup-PilotDrivers([string]$ParentFolder) {
        $dest = Join-Path $ParentFolder ('DriverBackup_{0}_{1:yyyyMMdd_HHmmss}' -f $env:COMPUTERNAME, (Get-Date))
        New-Item -ItemType Directory -Path $dest -Force | Out-Null
        Write-PilotLog "Backing up third-party drivers to $dest ..."
        $out = & pnputil.exe /export-driver * "$dest" 2>&1
        foreach ($line in $out) { if ("$line".Trim()) { Write-PilotLog ("    " + "$line".Trim()) } }
        if ($LASTEXITCODE -ne 0) {
            Write-PilotLog 'pnputil reported a problem, trying DISM export instead...'
            Export-WindowsDriver -Online -Destination $dest | Out-Null
        }
        Get-CimInstance Win32_PnPSignedDriver |
            Where-Object DeviceName |
            Select-Object DeviceName, DeviceClass, Manufacturer, DriverVersion, DriverDate, DriverProviderName, InfName, HardWareID |
            Export-Csv -Path (Join-Path $dest 'device-list.csv') -NoTypeInformation -Encoding UTF8
        $count = @(Get-ChildItem -Path $dest -Directory).Count
        Write-PilotLog "Backup finished: $count driver package(s) saved, plus device-list.csv."
        return $dest
    }

    function Restore-PilotDrivers([string]$Folder) {
        Write-PilotLog "Installing drivers from $Folder ..."
        $out = & pnputil.exe /add-driver (Join-Path $Folder '*.inf') /subdirs /install 2>&1
        foreach ($line in $out) { if ("$line".Trim()) { Write-PilotLog ("    " + "$line".Trim()) } }
        Write-PilotLog 'Restore finished. Restart the PC if a driver asks for it.'
        return $LASTEXITCODE
    }
}

$init = [powershell]::Create()
$init.Runspace = $Worker
[void]$init.AddScript($WorkerInit.ToString())
[void]$init.Invoke()
$init.Dispose()
#endregion

#region ---- Window -------------------------------------------------------------
[xml]$Xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="DriverPilot - Driver Updater" Width="1180" Height="720" MinWidth="900" MinHeight="520"
        WindowStartupLocation="CenterScreen" Background="#F4F6F8" FontFamily="Segoe UI" FontSize="13">
  <Window.Resources>
    <Style TargetType="Button">
      <Setter Property="Padding" Value="14,7"/>
      <Setter Property="Margin" Value="0,0,8,0"/>
      <Setter Property="Background" Value="White"/>
      <Setter Property="BorderBrush" Value="#C9D1D9"/>
      <Setter Property="Cursor" Value="Hand"/>
    </Style>
    <Style x:Key="Primary" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="Background" Value="#0B6BCB"/>
      <Setter Property="Foreground" Value="White"/>
      <Setter Property="BorderBrush" Value="#0B6BCB"/>
      <Setter Property="FontWeight" Value="SemiBold"/>
    </Style>
    <Style TargetType="DataGrid">
      <Setter Property="AutoGenerateColumns" Value="False"/>
      <Setter Property="CanUserAddRows" Value="False"/>
      <Setter Property="HeadersVisibility" Value="Column"/>
      <Setter Property="GridLinesVisibility" Value="Horizontal"/>
      <Setter Property="HorizontalGridLinesBrush" Value="#E5E8EB"/>
      <Setter Property="RowHeight" Value="28"/>
      <Setter Property="Background" Value="White"/>
      <Setter Property="BorderBrush" Value="#D8DEE4"/>
      <Setter Property="SelectionMode" Value="Extended"/>
    </Style>
  </Window.Resources>
  <DockPanel>
    <Border DockPanel.Dock="Top" Background="#0F2741" Padding="20,14">
      <DockPanel>
        <StackPanel>
          <TextBlock Text="DriverPilot" Foreground="White" FontSize="22" FontWeight="Bold"/>
          <TextBlock Text="Scan devices, find newer drivers from Windows Update, install, back up and restore."
                     Foreground="#A9C1DA"/>
        </StackPanel>
        <TextBlock x:Name="Summary" HorizontalAlignment="Right" VerticalAlignment="Center"
                   Foreground="White" FontSize="15" FontWeight="SemiBold" Text="Click 'Scan now' to start"/>
      </DockPanel>
    </Border>

    <Border DockPanel.Dock="Top" Background="White" BorderBrush="#D8DEE4" BorderThickness="0,0,0,1" Padding="16,10">
      <WrapPanel>
        <Button x:Name="BtnScan" Content="Scan now" Style="{StaticResource Primary}"/>
        <Button x:Name="BtnInstall" Content="Update selected" Style="{StaticResource Primary}" IsEnabled="False"/>
        <Button x:Name="BtnSelectAll" Content="Select all"/>
        <Button x:Name="BtnSelectNone" Content="Select none"/>
        <Button x:Name="BtnRestorePoint" Content="Create restore point"/>
        <Button x:Name="BtnBackup" Content="Back up drivers"/>
        <Button x:Name="BtnRestore" Content="Restore drivers"/>
        <Button x:Name="BtnDevMgr" Content="Device Manager"/>
        <CheckBox x:Name="ChkRestorePoint" Content="Create restore point before updating" IsChecked="True"
                  VerticalAlignment="Center" Margin="8,0,16,0"/>
        <CheckBox x:Name="ChkOptional" Content="Show optional drivers" IsChecked="True" VerticalAlignment="Center"/>
      </WrapPanel>
    </Border>

    <Border DockPanel.Dock="Bottom" Background="White" BorderBrush="#D8DEE4" BorderThickness="0,1,0,0" Padding="16,6">
      <DockPanel>
        <ProgressBar x:Name="Progress" Width="160" Height="12" DockPanel.Dock="Right" IsIndeterminate="False" Visibility="Hidden"/>
        <TextBlock x:Name="StatusText" Text="Ready." VerticalAlignment="Center" TextTrimming="CharacterEllipsis"/>
      </DockPanel>
    </Border>

    <TabControl Margin="12" x:Name="Tabs">
      <TabItem Header="  Driver updates  ">
        <DataGrid x:Name="GridUpdates">
          <DataGrid.Columns>
            <DataGridTemplateColumn Header="" Width="36">
              <DataGridTemplateColumn.CellTemplate>
                <DataTemplate>
                  <CheckBox IsChecked="{Binding Selected, Mode=TwoWay, UpdateSourceTrigger=PropertyChanged}"
                            HorizontalAlignment="Center" VerticalAlignment="Center"/>
                </DataTemplate>
              </DataGridTemplateColumn.CellTemplate>
            </DataGridTemplateColumn>
            <DataGridTextColumn Header="Device" Binding="{Binding Device}" Width="2*" IsReadOnly="True"/>
            <DataGridTextColumn Header="Class" Binding="{Binding DeviceClass}" Width="90" IsReadOnly="True"/>
            <DataGridTextColumn Header="Current version" Binding="{Binding CurrentVersion}" Width="120" IsReadOnly="True"/>
            <DataGridTextColumn Header="Current date" Binding="{Binding CurrentDate}" Width="95" IsReadOnly="True"/>
            <DataGridTextColumn Header="New driver" Binding="{Binding NewDriver}" Width="3*" IsReadOnly="True"/>
            <DataGridTextColumn Header="New date" Binding="{Binding NewDate}" Width="95" IsReadOnly="True"/>
            <DataGridTextColumn Header="Size" Binding="{Binding Size}" Width="75" IsReadOnly="True"/>
            <DataGridTextColumn Header="Type" Binding="{Binding Kind}" Width="95" IsReadOnly="True"/>
            <DataGridTextColumn Header="Status" Binding="{Binding Status}" Width="1.5*" IsReadOnly="True"/>
          </DataGrid.Columns>
        </DataGrid>
      </TabItem>
      <TabItem Header="  All devices  ">
        <DockPanel>
          <CheckBox x:Name="ChkProblemsOnly" DockPanel.Dock="Top" Margin="2,6,0,8"
                    Content="Show only devices with problems (missing or broken drivers)"/>
          <DataGrid x:Name="GridDevices" IsReadOnly="True">
            <DataGrid.Columns>
              <DataGridTextColumn Header="Device" Binding="{Binding Name}" Width="2*"/>
              <DataGridTextColumn Header="Class" Binding="{Binding DeviceClass}" Width="100"/>
              <DataGridTextColumn Header="Manufacturer" Binding="{Binding Manufacturer}" Width="1.2*"/>
              <DataGridTextColumn Header="Driver version" Binding="{Binding DriverVersion}" Width="120"/>
              <DataGridTextColumn Header="Driver date" Binding="{Binding DriverDate}" Width="95"/>
              <DataGridTextColumn Header="Provider" Binding="{Binding Provider}" Width="1.2*"/>
              <DataGridTextColumn Header="INF" Binding="{Binding InfName}" Width="100"/>
              <DataGridTextColumn Header="Signed" Binding="{Binding Signed}" Width="60"/>
              <DataGridTextColumn Header="Status" Binding="{Binding Status}" Width="1.5*"/>
            </DataGrid.Columns>
          </DataGrid>
        </DockPanel>
      </TabItem>
      <TabItem Header="  Activity log  ">
        <TextBox x:Name="LogBox" IsReadOnly="True" FontFamily="Consolas" FontSize="12"
                 VerticalScrollBarVisibility="Auto" HorizontalScrollBarVisibility="Auto" TextWrapping="NoWrap"/>
      </TabItem>
    </TabControl>
  </DockPanel>
</Window>
'@

$Window = [Windows.Markup.XamlReader]::Load((New-Object System.Xml.XmlNodeReader $Xaml))
$ui = @{}
foreach ($n in 'Summary','BtnScan','BtnInstall','BtnSelectAll','BtnSelectNone','BtnRestorePoint','BtnBackup',
               'BtnRestore','BtnDevMgr','ChkRestorePoint','ChkOptional','Progress','StatusText','Tabs',
               'GridUpdates','GridDevices','ChkProblemsOnly','LogBox') {
    $ui[$n] = $Window.FindName($n)
}

$UpdateRows = New-Object 'System.Collections.ObjectModel.ObservableCollection[DriverPilot.UpdateRow]'
$AllUpdateRows = New-Object System.Collections.Generic.List[DriverPilot.UpdateRow]
$DeviceRows = New-Object 'System.Collections.ObjectModel.ObservableCollection[DriverPilot.DeviceRow]'
$AllDeviceRows = New-Object System.Collections.Generic.List[DriverPilot.DeviceRow]
$ui.GridUpdates.ItemsSource = $UpdateRows
$ui.GridDevices.ItemsSource = $DeviceRows
#endregion

#region ---- UI helpers ---------------------------------------------------------
$script:Task = $null

function Set-Busy([bool]$Busy, [string]$Text) {
    foreach ($b in 'BtnScan','BtnInstall','BtnRestorePoint','BtnBackup','BtnRestore','BtnSelectAll','BtnSelectNone') {
        $ui[$b].IsEnabled = -not $Busy
    }
    if (-not $Busy) { $ui.BtnInstall.IsEnabled = ($UpdateRows.Count -gt 0) }
    $ui.Progress.Visibility = if ($Busy) { 'Visible' } else { 'Hidden' }
    $ui.Progress.IsIndeterminate = $Busy
    if ($Text) { $ui.StatusText.Text = $Text }
}

function Start-PilotTask([string]$Text, [string]$Script, [object[]]$Arguments, [scriptblock]$OnComplete) {
    $ps = [powershell]::Create()
    $ps.Runspace = $Worker
    [void]$ps.AddScript($Script)
    foreach ($a in $Arguments) { [void]$ps.AddArgument($a) }
    $Sync.Cancel = $false
    $script:Task = @{ PS = $ps; Handle = $ps.BeginInvoke(); OnComplete = $OnComplete }
    Set-Busy $true $Text
}

function Show-Message([string]$Text, [string]$Icon = 'Information') {
    [void][System.Windows.MessageBox]::Show($Window, $Text, 'DriverPilot', 'OK', $Icon)
}

function Update-Filters {
    $UpdateRows.Clear()
    foreach ($r in $AllUpdateRows) {
        if ($ui.ChkOptional.IsChecked -or $r.Kind -ne 'Optional') { $UpdateRows.Add($r) }
    }
    $DeviceRows.Clear()
    foreach ($d in $AllDeviceRows) {
        if (-not $ui.ChkProblemsOnly.IsChecked -or $d.HasProblem) { $DeviceRows.Add($d) }
    }
    $problems = @($AllDeviceRows | Where-Object HasProblem).Count
    $ui.Summary.Text = '{0} update(s) available  |  {1} device(s) with problems  |  {2} devices' -f $UpdateRows.Count, $problems, $AllDeviceRows.Count
    $ui.BtnInstall.IsEnabled = ($UpdateRows.Count -gt 0) -and ($null -eq $script:Task)
}

function Select-FolderPath([string]$Description, [bool]$AllowNew) {
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = $Description
    $dlg.ShowNewFolderButton = $AllowNew
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { return $dlg.SelectedPath }
    return $null
}

# Poll the worker: move log lines to the UI and run the completion callback.
$Timer = New-Object System.Windows.Threading.DispatcherTimer
$Timer.Interval = [TimeSpan]::FromMilliseconds(250)
$Timer.Add_Tick({
    $line = $null
    $added = $false
    while ($Sync.Log.TryDequeue([ref]$line)) {
        $ui.LogBox.AppendText($line + [Environment]::NewLine)
        $ui.StatusText.Text = $line
        $added = $true
    }
    if ($added) { $ui.LogBox.ScrollToEnd() }

    $t = $script:Task
    if ($t -and $t.Handle.IsCompleted) {
        $script:Task = $null
        $output = $null; $err = $null
        try {
            $output = $t.PS.EndInvoke($t.Handle)
            if ($t.PS.Streams.Error.Count -gt 0) { $err = $t.PS.Streams.Error[0].ToString() }
        } catch {
            $err = $_.Exception.InnerException.Message
            if (-not $err) { $err = $_.Exception.Message }
        } finally { $t.PS.Dispose() }
        Set-Busy $false 'Ready.'
        if ($err) {
            $ui.LogBox.AppendText("ERROR: $err" + [Environment]::NewLine)
            $ui.StatusText.Text = "Error: $err"
            Show-Message "Something went wrong:`n`n$err" 'Error'
        }
        if ($t.OnComplete) {
            $result = if ($output -and $output.Count -gt 0) { $output[$output.Count - 1] } else { $null }
            try { & $t.OnComplete $result } catch { Show-Message $_.Exception.Message 'Error' }
        }
    }
})
$Timer.Start()
#endregion

#region ---- Button actions -----------------------------------------------------
$ui.BtnScan.Add_Click({
    Start-PilotTask 'Scanning devices and checking Windows Update...' 'Find-PilotDriverUpdates' @() {
        param($r)
        if (-not $r) { return }
        $AllDeviceRows.Clear()
        foreach ($d in ($r.Devices | Sort-Object @{e={-not $_.HasProblem}}, DeviceClass, Name)) {
            $row = New-Object DriverPilot.DeviceRow
            foreach ($p in 'Name','DeviceClass','Manufacturer','DriverVersion','DriverDate','Provider','InfName','Signed','Status','DeviceID') {
                $row.$p = [string]$d.$p
            }
            $row.HasProblem = [bool]$d.HasProblem
            $AllDeviceRows.Add($row)
        }
        $AllUpdateRows.Clear()
        foreach ($u in ($r.Updates | Sort-Object Kind, Device)) {
            $row = New-Object DriverPilot.UpdateRow
            foreach ($p in 'UpdateID','Device','DeviceClass','CurrentVersion','CurrentDate','NewDriver','NewDate','Manufacturer','Size','Kind') {
                $row.$p = [string]$u.$p
            }
            $row.Status   = if ($u.Missing) { 'Fixes a missing/broken driver' } else { 'Update available' }
            $row.Selected = ($u.Kind -eq 'Recommended') -or [bool]$u.Missing
            $AllUpdateRows.Add($row)
        }
        Update-Filters
        $ui.Tabs.SelectedIndex = 0
        if ($AllUpdateRows.Count -eq 0) {
            Show-Message 'Your drivers are up to date according to Windows Update.'
        }
    }
})

$ui.BtnInstall.Add_Click({
    $chosen = @($UpdateRows | Where-Object Selected)
    if ($chosen.Count -eq 0) { Show-Message 'Tick at least one driver to update.'; return }
    $msg = "Install {0} driver update(s)?`n`nKeep the PC plugged in. Your screen may flicker while display drivers install." -f $chosen.Count
    if ([System.Windows.MessageBox]::Show($Window, $msg, 'DriverPilot', 'YesNo', 'Question') -ne 'Yes') { return }
    foreach ($c in $chosen) { $c.Status = 'Queued' }
    $ids = [string[]]@($chosen | ForEach-Object UpdateID)
    $ui.Tabs.SelectedIndex = 0
    $taskArgs = @($ids, [bool]$ui.ChkRestorePoint.IsChecked)
    Start-PilotTask 'Installing drivers...' 'param($ids, $rp) Install-PilotDriverUpdates -UpdateIds $ids -RestorePoint $rp' $taskArgs {
        param($r)
        if (-not $r) { return }
        foreach ($row in $AllUpdateRows) {
            if ($r.Results.ContainsKey($row.UpdateID)) {
                $row.Status = $r.Results[$row.UpdateID]
                if ($row.Status -like 'Installed*') { $row.Selected = $false }
            }
        }
        if ($r.RebootRequired) {
            if ([System.Windows.MessageBox]::Show($Window, 'Some drivers need a restart to finish installing. Restart now?',
                    'DriverPilot', 'YesNo', 'Question') -eq 'Yes') {
                Restart-Computer -Force
            }
        } else {
            Show-Message 'Finished. See the Status column and the Activity log for details.'
        }
    }
})

$ui.BtnSelectAll.Add_Click({ foreach ($r in $UpdateRows) { $r.Selected = $true } })
$ui.BtnSelectNone.Add_Click({ foreach ($r in $UpdateRows) { $r.Selected = $false } })
$ui.ChkOptional.Add_Click({ Update-Filters })
$ui.ChkProblemsOnly.Add_Click({ Update-Filters })

$ui.BtnRestorePoint.Add_Click({
    Start-PilotTask 'Creating restore point...' 'New-PilotRestorePoint "DriverPilot - manual restore point"' @() {
        param($ok)
        if ($ok) { Show-Message 'Restore point created.' }
        else { Show-Message "Could not create a restore point. Make sure System Protection is turned on for drive C: (Start > 'Create a restore point')." 'Warning' }
    }
})

$ui.BtnBackup.Add_Click({
    $folder = Select-FolderPath 'Choose where to save the driver backup (a USB drive or another disk is best).' $true
    if (-not $folder) { return }
    Start-PilotTask 'Backing up drivers...' 'param($f) Backup-PilotDrivers -ParentFolder $f' @($folder) {
        param($dest)
        if ($dest) {
            Show-Message "Driver backup saved to:`n$dest"
            Start-Process explorer.exe -ArgumentList "`"$dest`""
        }
    }
})

$ui.BtnRestore.Add_Click({
    $folder = Select-FolderPath 'Choose a DriverBackup_... folder created by DriverPilot (or any folder of .inf drivers).' $false
    if (-not $folder) { return }
    if (-not (Get-ChildItem -Path $folder -Filter *.inf -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1)) {
        Show-Message 'That folder does not contain any driver (.inf) files.' 'Warning'; return
    }
    $msg = "Install all drivers found in:`n$folder`n`nWindows only installs a backed-up driver if it suits a device in this PC."
    if ([System.Windows.MessageBox]::Show($Window, $msg, 'DriverPilot', 'YesNo', 'Question') -ne 'Yes') { return }
    Start-PilotTask 'Restoring drivers...' 'param($f) Restore-PilotDrivers -Folder $f' @($folder) {
        param($code)
        Show-Message 'Driver restore finished. Check the Activity log, then restart your PC.'
        $ui.Tabs.SelectedIndex = 2
    }
})

$ui.BtnDevMgr.Add_Click({ Start-Process devmgmt.msc })

$Window.Add_Closing({
    param($s, $e)
    if ($script:Task) {
        $ans = [System.Windows.MessageBox]::Show($Window,
            'DriverPilot is still working. Closing now may interrupt a driver install. Close anyway?',
            'DriverPilot', 'YesNo', 'Warning')
        if ($ans -ne 'Yes') { $e.Cancel = $true; return }
        $Sync.Cancel = $true
    }
    $Timer.Stop()
})
#endregion

[void]$Window.ShowDialog()
try { $Worker.Close(); $Worker.Dispose() } catch {}
