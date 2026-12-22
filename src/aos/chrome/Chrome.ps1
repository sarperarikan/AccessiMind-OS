$ErrorActionPreference='Stop'
$scriptPath=Join-Path $PSScriptRoot 'install.sh'
$payload=[Convert]::ToBase64String([IO.File]::ReadAllBytes($scriptPath))
$payload | & "$env:SystemRoot\System32\wsl.exe" -d AccessiMind-OS -u root --cd / -e bash -o pipefail -c 'tr -d [:space:] | base64 -d | bash -s'
if ($LASTEXITCODE) { throw 'Chrome kurulumu tamamlanamadi.' }
