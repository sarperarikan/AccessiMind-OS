param([switch]$ScanOnly)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
. "$PSScriptRoot\Probe.ps1"
function Initialize-ReaderDisplay([bool]$Cold) {
    # WSL may emit unrelated drive warnings on stderr. Check native exit codes.
    $ErrorActionPreference='Continue'
    $wsl = "$env:SystemRoot\System32\wsl.exe"
    $guest = @('-d','AccessiMind-OS','--cd','/','-u','reader','-e')
    $readMode = 'grep -F use_gfxredir /mnt/wslg/weston.log | tail -1'
    $mode = Get-ReaderDisplayMode @(& $wsl @guest timeout 2 sh -c $readMode 2>$null)
    if ($Cold -and $mode -eq 'copy') {
        # Only before the first GUI client. Do not interrupt a running desktop.
        $idle = 'set -e; clients=$(DISPLAY=:0 xlsclients -a); test ${#clients} -eq 0; pgrep -x ''Xephyr|am-broker'' >/dev/null && exit 1; test $? -eq 1'
        & $wsl @guest timeout 3 sh -c $idle 2>$null | Out-Null
        if (Test-ReaderDisplayRepair $mode $Cold ($LASTEXITCODE -eq 0)) {
            # One graceful refresh of this distro's compositor after the shared
            # memory mount is ready. WSLGd supervises and relaunches Weston.
            $refresh = @'
set -e
mountpoint -q /mnt/shared_memory
grep -F use_gfxredir /mnt/wslg/weston.log | tail -1 | grep -q '= 0$'
pid=$(pgrep -x weston)
test $(echo $pid | wc -w) = 1
pgrep -ax weston | grep -q '^'$pid' /usr/bin/weston --backend=rdp-backend.so '
kill -TERM $pid
for i in $(seq 1 40); do
    sleep 0.2
    next=$(pgrep -x weston || true)
    if test x$next != x && test x$next != x$pid && test -S /mnt/wslg/.X11-unix/X0; then exit 0; fi
done
exit 1
'@
            $refresh = $refresh.Replace("`r",'')
            & $wsl -d AccessiMind-OS --system --exec timeout 10 sh -c $refresh 2>$null | Out-Null
        }
    }
    # Do not launch Xephyr against a socket that is not yet accepting clients.
    $waitForX = 'until DISPLAY=:0 xdotool getdisplaygeometry >/dev/null 2>&1; do sleep 0.2; done'
    & $wsl @guest timeout 6 sh -c $waitForX 2>$null | Out-Null
    $mode = Get-ReaderDisplayMode @(& $wsl @guest timeout 2 sh -c $readMode 2>$null)
    if ($mode -eq 'shared') { Write-Output 'WSLg: VAIL (shared memory / paylaşımlı bellek)' }
    elseif ($mode -eq 'copy') { Write-Output 'WSLg: RAIL (copy mode / kopyalama modu)' }
}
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
    $cold=$false
    try {
        $running = & "$env:SystemRoot\System32\wsl.exe" --list --running --quiet 2>$null
        $cold = $LASTEXITCODE -eq 0 -and !((($running -join '') -replace "`0",'').Trim())
    } catch {}
    $share=[IO.Directory]::CreateDirectory((Join-Path $PSScriptRoot Shared))
    if ($share.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Shared gerçek bir klasör olmalı.' }
    foreach ($argsList in @(@('optional','off'),@('shared','rw',$share.FullName))) {
        & "$env:SystemRoot\System32\wsl.exe" -d AccessiMind-OS --cd / -u root -e /usr/local/sbin/am-share @argsList
        if ($LASTEXITCODE) { throw 'Dosya paylaşımı hazırlanamadı. Açık dosyaları kontrol edin.' }
    }
    try { Initialize-ReaderDisplay $cold } catch { Write-Output 'WSLg: default / varsayılan' }
    Write-Output "LAUNCH $($p.Width) $($p.Height) $($p.Profile)"
} catch { Write-Output $_.Exception.Message; exit 1 }
