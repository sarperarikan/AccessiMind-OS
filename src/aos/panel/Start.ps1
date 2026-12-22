param([switch]$ScanOnly)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
. "$PSScriptRoot\Probe.ps1"
function Get-Registration {
    $key='HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss'
    if (Test-Path $key) {
        Get-ChildItem $key | Where-Object { $_.GetValue('DistributionName') -eq 'AccessiMind-OS' }
    }
}
try {
    $disk=Join-Path $PSScriptRoot System
    $image="$disk.tar.gz"
    $reg=Get-Registration
    $p=Get-ReaderProfile -Root $PSScriptRoot -Installed:([bool]$reg)
    Write-Output $p.Summary
    if (!$p.Ready) { throw ($p.Reasons -join ' ') }
    if ($ScanOnly) {
        $lines = @($p.Summary)
        foreach ($item in @('Win32_VideoController','Win32_SoundDevice')) {
            try {
                $names = @(Get-CimInstance $item -Property Name -OperationTimeoutSec 3 -ErrorAction Stop | ForEach-Object { $_.Name } | Select-Object -Unique)
                if ($names.Count) {
                    $label = if ($item -eq 'Win32_VideoController') {'Grafik aygıtı'} else {'Ses aygıtları'}
                    $lines += "$label   $($names -join ', ')"
                }
            } catch {}
        }
        Write-Output ("SCAN " + ($lines -join ' • '))
        exit 0
    }
    if (!$reg) {
        if ((Test-Path -LiteralPath $disk) -and (Get-ChildItem -LiteralPath $disk -Force)) { throw 'System dizininde kayıt dışı veriler var. Kurulum durduruldu.' }
        Write-Output 'Sistem arşivi doğrulanıyor…'
        $stream=[IO.File]::OpenRead($image)
        $sha=[Security.Cryptography.SHA256]::Create()
        try { $actual=[BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','') }
        finally { $stream.Dispose(); $sha.Dispose() }
        if ($actual -ne ([IO.File]::ReadAllText("$image.sha256").Trim() -split "\s+")[0]) { throw 'Arşiv sağlama toplamı eşleşmedi.' }
        Write-Output 'Linux ilk kez kuruluyor. Bu işlem birkaç dakika sürebilir.'
        [IO.Directory]::CreateDirectory($disk) | Out-Null
        & "$env:SystemRoot\System32\wsl.exe" --import AccessiMind-OS $disk $image --version 2 | Out-Null
        if ($LASTEXITCODE) { throw 'WSL içe aktarma başarısız.' }
        $reg=Get-Registration
    }
    if (!$reg -or $reg.GetValue('BasePath').Replace('\\?\','').TrimEnd('\') -ne $disk -or $reg.GetValue('Version') -ne 2) {
        throw 'AccessiMind-OS başka konumda kayıtlı veya WSL 2 kullanmıyor. İlk kurulum klasöründen başlatın.'
    }
    $share=[IO.Directory]::CreateDirectory((Join-Path $PSScriptRoot Shared))
    if ($share.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Shared gerçek bir klasör olmalı.' }
    foreach ($argsList in @(@('optional','off'),@('shared','rw',$share.FullName))) {
        & "$env:SystemRoot\System32\wsl.exe" -d AccessiMind-OS --cd / -u root -e /usr/local/sbin/am-share @argsList
        if ($LASTEXITCODE) { throw 'Dosya paylaşımı hazırlanamadı. Açık dosyaları kontrol edin.' }
    }
    Write-Output "LAUNCH $($p.Width) $($p.Height) $($p.Profile)"
} catch { Write-Output $_.Exception.Message; exit 1 }