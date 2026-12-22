$ErrorActionPreference='Stop'
$dir=Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'AccessiMind OS'
$marker='am-test-'+[guid]::NewGuid().ToString('N')
$hostFile=Join-Path $dir "Shared\$marker"
function Invoke-AOS([string]$account,[string[]]$command) {
    & wsl.exe -d AccessiMind-OS --cd / -u $account -e @command
    if ($LASTEXITCODE) {throw "Linux command failed $LASTEXITCODE"}
}
Invoke-AOS reader @('test','-f','/etc/accessimind-release')
Invoke-AOS reader @('test','!','-e','/mnt/c/Windows')
& wsl.exe -d AccessiMind-OS --cd / -u reader -e mountpoint -q /mnt/Windows
if ($LASTEXITCODE -ne 32) { throw 'Optional mount in use or unavailable' }
try {
    [IO.File]::WriteAllText($hostFile,'test')
    Invoke-AOS reader @('grep','-qx','test',"/mnt/Shared/$marker")
    Invoke-AOS reader @('sed','-i','s/test/ok/',"/mnt/Shared/$marker")
    if([IO.File]::ReadAllText($hostFile).Trim() -ne 'ok'){throw 'Shared write failed'}
    'PASS Shared bidirectional'
    Invoke-AOS root @('/usr/local/sbin/am-share','optional','ro',"$dir\Shared")
    Invoke-AOS reader @('grep','-qx','ok',"/mnt/Windows/$marker")
    Invoke-AOS reader @('test','!','-w',"/mnt/Windows/$marker")
    'PASS read-only'
    Invoke-AOS root @('/usr/local/sbin/am-share','optional','rw',"$dir\Shared")
    Invoke-AOS reader @('test','-w',"/mnt/Windows/$marker")
    'PASS read-write'
} finally {
    Invoke-AOS root @('/usr/local/sbin/am-share','optional','off')
    if([IO.File]::Exists($hostFile)){[IO.File]::Delete($hostFile)}
}
Invoke-AOS reader @('test','!','-e',"/mnt/Windows/$marker")
'PASS detached'