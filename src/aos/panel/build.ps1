param([string]$Destination,[switch]$PublicRelease)
$ErrorActionPreference='Stop'
$dest=Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'AccessiMind OS'
if ((Split-Path (Split-Path $dest) -Leaf) -eq 'Kaynaklar') { $dest=Join-Path (Split-Path (Split-Path $dest)) 'AccessiMind OS' }
if ($Destination) { $dest = $Destination }
[IO.Directory]::CreateDirectory($dest)|Out-Null
Copy-Item "$PSScriptRoot\Probe.ps1","$PSScriptRoot\Start.ps1" $dest
$bridge=if($PublicRelease){Join-Path $PSScriptRoot '..\bridge.exe'}else{Join-Path $dest 'IbmHost.exe'}
$ibm=Join-Path $PSScriptRoot '..\ibm'
& "$env:windir\Microsoft.NET\Framework\v4.0.30319\csc.exe" /nologo /platform:x86 /target:winexe /codepage:65001 "/resource:$ibm\relay.py,relay" "/out:$bridge" "$ibm\Host.cs" "$ibm\Eci.cs" "/resource:$ibm\output.py,output" "$ibm\DirectOutput.cs" "$ibm\OutputHost.cs"
if($LASTEXITCODE){throw 'IBM TTS build failed.'}
$extras=@()
if ($PublicRelease) {
    $extras=@("/resource:$bridge,bridge","/resource:$PSScriptRoot\..\reader-extras.py,addons","$PSScriptRoot\ReaderExtras.cs")
}
$edition = if($PublicRelease){ '/define:PUBLIC_RELEASE' } else { "$PSScriptRoot\Personal.cs" }
& "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /platform:x64 /target:winexe /codepage:65001 /reference:System.Management.dll "/out:$dest\AccessiMindOS.exe" "$PSScriptRoot\WslSetup.cs" "$PSScriptRoot\PanelLanguage.cs" "$PSScriptRoot\Desktop.cs" "$PSScriptRoot\DualBoot.cs" "$PSScriptRoot\PanelUpdate.cs" /reference:System.Web.Extensions.dll "$PSScriptRoot\ClipboardBridge.cs" "$PSScriptRoot\Keyboard.cs" "$PSScriptRoot\TouchRelay.cs" "$PSScriptRoot\Audio.cs" "$PSScriptRoot\Hardware.cs" "$PSScriptRoot\Playback.cs" "$PSScriptRoot\Announce.cs" "$PSScriptRoot\Wizard.cs" "$PSScriptRoot\FirstRun.cs" "$PSScriptRoot\PanelSettings.cs" "$PSScriptRoot\Navigation.cs" "$PSScriptRoot\Account.cs" $edition @extras
if($LASTEXITCODE){throw 'Derleme başarısız.'}
& "$PSScriptRoot\..\opendive\ollama\build.ps1" -Destination $dest
if (!$PublicRelease) { Copy-Item "$PSScriptRoot\Kullanim.txt" $dest }
