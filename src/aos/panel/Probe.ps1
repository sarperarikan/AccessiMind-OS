# Dot-source only. Detection is read-only and must not launch a distribution.
function Resolve-ReaderProfile {
    param([hashtable]$Facts, [switch]$Installed)

    $reasons = [Collections.Generic.List[string]]::new()
    if ($Facts.Arch -ne 'AMD64') {
        $reasons.Add('Bu paket x86-64 işlemci ve 64 bit Windows gerektirir. ARM ve 32 bit Windows desteklenmiyor.')
    }
    if ($Facts.Hypervisor -eq $false) {
        $reasons.Add('Windows hipervizörü etkin değil. Donanım sanallaştırmasını ve Sanal Makine Platformu özelliğini denetleyin.')
    }
    $version = ([string]$Facts.Version).Replace([string][char]0, '')
    # Version labels are localized. Look for WSL and WSLg independently.
    if ($version -notmatch '(?im)^\s*WSL(?!g)[^\r\n]*?\d+\.\d+' -or
        $version -notmatch '(?im)^\s*WSLg[^\r\n\d]*[1-9]\d*\.\d+') {
        $reasons.Add('WSL 2 ve WSLg doğrulanamadı. WSL kurulumunu ve wsl --update komutunu denetleyin.')
    }
    if ($Facts.GuiDisabled) {
        $reasons.Add('WSLg, .wslconfig içinde guiApplications=false ile kapalı.')
    }
    $required = if ($Installed) { 1 } else { 22 }
    if ($Facts.FreeBytes -lt 0) {
        $reasons.Add('Yerel kurulum sürücüsündeki boş alan okunamadı.')
    } elseif ($Facts.FreeBytes -lt ($required * 1GB)) {
        $reasons.Add("Bu işlem için en az $required GiB boş alan ayırın.")
    }

    $profile = 'low'
    if ($Facts.Cores -ge 4 -and $Facts.RamMB -ge 7168 -and $Facts.AvailableMB -ge 3072) {
        $profile = 'balanced'
    }
    if ($Facts.Cores -ge 8 -and $Facts.RamMB -ge 14336 -and $Facts.AvailableMB -ge 6144) {
        $profile = 'high'
    }
    $tier = @{
        low = @(1024, 768, 'Ekonomik')
        balanced = @(1440, 900, 'Dengeli')
        high = @(1920, 1080, 'Yüksek')
    }[$profile]
    # Reserve room for the WSLg window frame in logical pixels.
    $width = [Math]::Min([int]$tier[0], [int]$Facts.WorkWidth - 48)
    $height = [Math]::Min([int]$tier[1], [int]$Facts.WorkHeight - 80)
    if ($width -lt 640 -or $height -lt 480) {
        $reasons.Add('Kullanılabilir ekran alanı çok küçük. Windows görüntü ölçeğini veya çözünürlüğünü ayarlayın.')
    }
    $width = [Math]::Max(0, $width - ($width % 8))
    $height = [Math]::Max(0, $height - ($height % 2))
    $free = [Math]::Floor([double]$Facts.FreeBytes / 1GB)
    # Windows uses AMD64 for the instruction set on both Intel and AMD hosts.
    $arch = if ($Facts.Arch -eq 'AMD64') { 'x86-64' } else { $Facts.Arch }
    $model = if ($Facts['CpuName']) { [string]$Facts['CpuName'] } else { 'model okunamadı' }
    $topology = if ($Facts['PhysicalCores']) { "$($Facts['PhysicalCores']) fiziksel çekirdek, " } else { '' }
    $logical = if ($Facts['Threads']) { $Facts['Threads'] } else { $Facts.Cores }
    $memory = if ($Facts.RamMB -gt 0) { "Windows toplam belleği $($Facts.RamMB) MiB" } else { 'RAM okunamadı' }
    if ($Facts['InstalledBytes']) {
        $installedGiB = [math]::Round($Facts['InstalledBytes']/1GB, 2)
        $memory = "Takılı RAM $installedGiB GiB, $memory"
    }
    $storage = if ($free -ge 0) { "$free GiB boş alan" } else { 'boş alan bilinmiyor' }
    [pscustomobject]@{
        Ready = ($reasons.Count -eq 0)
        Reasons = $reasons.ToArray()
        Profile = $profile
        Width = $width
        Height = $height
        Cores = [int]$Facts.Cores
        RamMB = [long]$Facts.RamMB
        FreeGB = [long]$free
        Summary = "İşlemci   $model. $topology$logical mantıksal işlemci. Mimari   $arch. $memory. Uygulama sürücüsünde $storage. $($tier[2]) profil. Linux pencere boyutu $width × $height."
    }
}

function Get-ReaderProfile {
    param([Parameter(Mandatory=$true)][string]$Root, [switch]$Installed)
    $facts = @{
        Arch = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
        Cores = [Environment]::ProcessorCount
        RamMB = 0
        AvailableMB = 0
        Hypervisor = $null
        FreeBytes = -1
        WorkWidth = 1024
        WorkHeight = 768
        Version = ''
        GuiDisabled = $false
    }
    try {
        $chips = @(Get-CimInstance Win32_Processor -Property Name,NumberOfCores,NumberOfLogicalProcessors -OperationTimeoutSec 3 -ErrorAction Stop)
        $facts.CpuName = (($chips.Name | Select-Object -Unique) -join ', ').Trim()
        $facts.PhysicalCores = ($chips | Measure-Object -Property NumberOfCores -Sum).Sum
        $facts.Threads = ($chips | Measure-Object -Property NumberOfLogicalProcessors -Sum).Sum
    } catch {}
    if (!$facts['CpuName']) {
        $facts.CpuName = [Microsoft.Win32.Registry]::GetValue('HKEY_LOCAL_MACHINE\HARDWARE\DESCRIPTION\System\CentralProcessor\0','ProcessorNameString','')
    }
    try {
        $facts.InstalledBytes = (Get-CimInstance Win32_PhysicalMemory -Property Capacity -OperationTimeoutSec 3 -ErrorAction Stop | Measure-Object -Property Capacity -Sum).Sum
    } catch {}
    try {
        $os = Get-CimInstance Win32_OperatingSystem -Property TotalVisibleMemorySize,FreePhysicalMemory -ErrorAction Stop
        $facts.RamMB = [long]($os.TotalVisibleMemorySize / 1024)
        $facts.AvailableMB = [long]($os.FreePhysicalMemory / 1024)
    } catch {
        try {
            Add-Type -AssemblyName Microsoft.VisualBasic -ErrorAction Stop
            $info = [Microsoft.VisualBasic.Devices.ComputerInfo]::new()
            $facts.RamMB = [long]($info.TotalPhysicalMemory / 1MB)
            $facts.AvailableMB = [long]($info.AvailablePhysicalMemory / 1MB)
        } catch { } # Unknown memory selects the lightest profile.
    }
    try {
        $facts.Hypervisor = (Get-CimInstance Win32_ComputerSystem -Property HypervisorPresent -ErrorAction Stop).HypervisorPresent
    } catch { }
    try {
        $drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot([IO.Path]::GetFullPath($Root)))
        if ($drive.DriveType -in @('Fixed','Removable')) {
            $facts.FreeBytes = $drive.AvailableFreeSpace
        }
    } catch { }
    try {
        Add-Type -AssemblyName System.Windows.Forms -ErrorAction Stop
        $area = [Windows.Forms.Screen]::PrimaryScreen.WorkingArea
        $facts.WorkWidth = $area.Width
        $facts.WorkHeight = $area.Height
    } catch { }
    try {
        $wsl = Join-Path $env:SystemRoot 'System32\wsl.exe'
        if ([Environment]::Is64BitOperatingSystem -and ![Environment]::Is64BitProcess) {
            $wsl = Join-Path $env:SystemRoot 'Sysnative\wsl.exe'
        }
        if (Test-Path -LiteralPath $wsl -PathType Leaf) {
            $si = [Diagnostics.ProcessStartInfo]::new($wsl, '--version')
            $si.UseShellExecute=$false
            $si.CreateNoWindow=$true
            $si.RedirectStandardInput=$true
            $si.RedirectStandardOutput=$true
            $si.RedirectStandardError=$true
            $probe=[Diagnostics.Process]::Start($si)
            try {
                $probe.StandardInput.Close()
                $stdout=$probe.StandardOutput.ReadToEndAsync()
                $stderr=$probe.StandardError.ReadToEndAsync()
                if (!$probe.WaitForExit(12000)) { $probe.Kill() }
                elseif ($probe.ExitCode -eq 0 -and $stdout.Wait(2000)) { $facts.Version=$stdout.Result }
            } finally { $probe.Dispose() }
        }
        $settings = Join-Path $env:USERPROFILE '.wslconfig'
        if (Test-Path -LiteralPath $settings -PathType Leaf) {
            $facts.GuiDisabled = [bool](Select-String -LiteralPath $settings -Pattern '^\s*guiApplications\s*=\s*false\s*(?:[#;].*)?$' -Quiet -ErrorAction Stop)
        }
    } catch { }
    Resolve-ReaderProfile -Facts $facts -Installed:$Installed
}

function Get-ReaderDisplayMode([string[]]$Lines) {
    $mode = 'unknown'
    foreach ($line in $Lines) {
        if ($line -match 'RDP backend: use_gfxredir\s*=\s*([01])\s*$') {
            $mode = if ($Matches[1] -eq '1') { 'shared' } else { 'copy' }
        }
    }
    return $mode
}

function Test-ReaderDisplayRepair([string]$Mode, [bool]$Cold, [bool]$IdleDisplay) {
    return $Cold -and $IdleDisplay -and $Mode -eq 'copy'
}

