param([Parameter(Mandatory=$true)][string]$Directory)
$ErrorActionPreference='Stop'
foreach($edition in 'Installed','Portable'){
 $path=(Resolve-Path "$Directory\Panel-$edition.exe").Path
 $bytes=[IO.File]::ReadAllBytes($path)
 $sig=[IO.File]::ReadAllBytes("$path.sig")
 $asm=[Reflection.Assembly]::Load($bytes)
 $version=$asm.GetName().Version
 $type=$asm.GetType('PanelUpdate',$true)
 $verify=$type.GetMethod('Verify',[Reflection.BindingFlags]'NonPublic,Static')
 if(!$verify.Invoke($null,@($bytes,$sig,$version,$edition))){throw 'Invalid signature'}
 if($verify.Invoke($null,@($bytes,$sig,$version,'Other'))){throw 'Accepted wrong edition'}
 $bytes[10]=$bytes[10] -bxor 1
 if($verify.Invoke($null,@($bytes,$sig,$version,$edition))){throw 'Accepted modified download'}
 $feed='[{"tag_name":"v1.10.0","assets":[{"name":"Panel-ED.exe"},{"name":"Panel-ED.exe.sig"}]},{"tag_name":"v2.0.0","assets":[{"name":"Panel-ED.exe"}]}]'.Replace('ED',$edition)
 $latest=$type.GetMethod('Latest',[Reflection.BindingFlags]'NonPublic,Static')
 foreach($installed in '1.9.0.0','1.11.0.0'){
  $new=$latest.Invoke($null,@($feed,[Version]$installed,$edition))
  if($new -ne (@([Version]$installed,[Version]'1.10.0.0')|Sort-Object -Descending)[0]){throw 'Version selection'}
 }
 Write-Output "$edition $version OK"
}
