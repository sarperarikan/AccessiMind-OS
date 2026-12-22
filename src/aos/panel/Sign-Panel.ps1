param([Parameter(Mandatory=$true)][string]$Directory)
$ErrorActionPreference='Stop'
$params=[System.Security.Cryptography.CspParameters]::new(24)
$params.KeyContainerName="AccessiMindOS.Panel.Release.1"
$params.Flags=[System.Security.Cryptography.CspProviderFlags]::UseExistingKey
$rsa=[Security.Cryptography.RSACryptoServiceProvider]::new($params)
try {
 if (!(Get-Content -LiteralPath "$PSScriptRoot\PanelUpdate.cs" -Raw).Contains($rsa.ToXmlString($false))) {throw 'Signing key mismatch'}
 foreach($edition in "Installed","Portable"){
  $file=(Resolve-Path -LiteralPath "$Directory\Panel-$edition.exe").Path
  $version=[Reflection.AssemblyName]::GetAssemblyName($file).Version.ToString(3)
  [byte[]]$data=[Text.Encoding]::ASCII.GetBytes("Panel/$edition/$version"+[char]10)+[IO.File]::ReadAllBytes($file)
  $sig=$rsa.SignData($data,"SHA256")
  if(!$rsa.VerifyData($data,"SHA256",$sig)){throw 'Invalid signature'}
  [IO.File]::WriteAllBytes("$file.sig",$sig)
  Write-Output "$edition $version"
 }
} finally {$rsa.Dispose()}
