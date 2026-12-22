param([string]$Destination=$PSScriptRoot)
$ErrorActionPreference='Stop'
[IO.Directory]::CreateDirectory($Destination) | Out-Null
& "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /platform:x64 /target:winexe /codepage:65001 /reference:System.Web.Extensions.dll "/resource:$PSScriptRoot\relay.py,relay" "/out:$Destination\OllamaBridge.exe" "$PSScriptRoot\Bridge.cs"
if($LASTEXITCODE){ throw 'Ollama bridge build failed.' }
