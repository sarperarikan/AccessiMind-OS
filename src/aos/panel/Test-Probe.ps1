$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
. (Join-Path $PSScriptRoot 'Probe.ps1')
$f = @{
    Arch='AMD64'; Cores=8; RamMB=16384; AvailableMB=7000; FreeBytes=22GB
    Version="WSL sürümü: 2.6.3.0" + [Environment]::NewLine + "WSLg sürümü: 1.0.71"
    GuiDisabled=$false; Hypervisor=$true; WorkWidth=1366; WorkHeight=728
}
function Confirm-ProbeCase([bool]$condition, [string]$case) {
    if (!$condition) { throw "Failed $case" }
    "PASS $case"
}
$p = Resolve-ReaderProfile $f
Confirm-ProbeCase ($p.Ready -and $p.Profile -eq 'high' -and $p.Width -eq 1312 -and $p.Height -eq 648 -and $p.Reasons.Count -eq 0) 'high and fit'
$f.CpuName='Intel(R) Core(TM) Ultra 7 258V'
$f.PhysicalCores=8
$f.Threads=8
$f.InstalledBytes=32GB
$summary=(Resolve-ReaderProfile $f).Summary
Confirm-ProbeCase ($summary -match '^İşlemci +Intel' -and $summary -notmatch 'AMD' -and $summary -match 'x86-64' -and $summary -match '8 fiziksel çekirdek' -and $summary -match '32 GiB') 'Intel model and x64 architecture'
$f.CpuName='AMD Ryzen 7'
$summary=(Resolve-ReaderProfile $f).Summary
Confirm-ProbeCase ($summary -match 'AMD Ryzen' -and $summary -notmatch 'AMD64') 'AMD model preserved'
$f.CpuName=''
Confirm-ProbeCase ((Resolve-ReaderProfile $f).Summary -notmatch 'AMD|Intel') 'unknown manufacturer'
$f.Cores=4
Confirm-ProbeCase ((Resolve-ReaderProfile $f).Profile -eq 'balanced') 'balanced'
$f.AvailableMB=2048
Confirm-ProbeCase ((Resolve-ReaderProfile $f).Profile -eq 'low') 'low available memory'
$f.RamMB=0
$f.Hypervisor=$null
Confirm-ProbeCase ((Resolve-ReaderProfile $f).Ready) 'unknown CIM'
$f.Version = $f.Version.ToCharArray() -join [char]0
Confirm-ProbeCase ((Resolve-ReaderProfile $f).Ready) 'UTF16 console'
$f.FreeBytes=1GB
Confirm-ProbeCase (!(Resolve-ReaderProfile $f).Ready -and (Resolve-ReaderProfile $f -Installed).Ready) 'installed free space'
$f.FreeBytes=22GB
foreach ($key in 'GuiDisabled','Arch','WorkHeight','Version','Hypervisor','FreeBytes') {
    $case = $f.Clone()
    $case[$key] = @{GuiDisabled=$true;Arch='ARM64';WorkHeight=340;Version='WSL version: 2.5.1';Hypervisor=$false;FreeBytes=-1}[$key]
    $p = Resolve-ReaderProfile $case
    Confirm-ProbeCase (!$p.Ready -and $p.Reasons.Count -eq 1) $key
}
Confirm-ProbeCase ((Get-ReaderDisplayMode @('RDP backend: use_gfxredir = 0','RDP backend: use_gfxredir = 1')) -eq 'shared') 'latest WSLg session'
Confirm-ProbeCase ((Get-ReaderDisplayMode @('RDP backend: use_gfxredir = 0')) -eq 'copy') 'WSLg copy'
Confirm-ProbeCase ((Get-ReaderDisplayMode @('missing')) -eq 'unknown') 'WSLg unknown'
Confirm-ProbeCase (!(Test-ReaderDisplayRepair 'copy' $false $true)) 'leave running sessions alone'
Confirm-ProbeCase (!(Test-ReaderDisplayRepair 'unknown' $true $true)) 'no repair on missing signal'
Confirm-ProbeCase (!(Test-ReaderDisplayRepair 'copy' $true $false)) 'leave busy display alone'
Confirm-ProbeCase (!(Test-ReaderDisplayRepair 'shared' $true $true)) 'no redundant refresh'
Confirm-ProbeCase (Test-ReaderDisplayRepair 'copy' $true $true) 'one refresh on idle cold launch'
Get-ReaderProfile -Root $PSScriptRoot | ConvertTo-Json

