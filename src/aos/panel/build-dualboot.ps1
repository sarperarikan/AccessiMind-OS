param([string]$Destination=(Join-Path $PSScriptRoot 'test-build'))
$ErrorActionPreference='Stop'
[IO.Directory]::CreateDirectory($Destination)|Out-Null
& "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /platform:x64 /target:winexe /define:STANDALONE,PUBLIC_RELEASE /codepage:65001 "/out:$Destination\AccessiMind-DualBoot-SecureBoot.exe" "$PSScriptRoot\DualBoot.cs" "$PSScriptRoot\PanelSettings.cs" "$PSScriptRoot\PanelLanguage.cs" "$PSScriptRoot\Account.cs"
if($LASTEXITCODE){throw 'Dual boot planner build failed'}
