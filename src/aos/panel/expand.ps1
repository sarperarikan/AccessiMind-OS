param([Parameter(Mandatory=$true)][string]$Archive,[Parameter(Mandatory=$true)][string]$Destination)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.IO.Compression,System.IO.Compression.FileSystem
$stream=[IO.File]::OpenRead($Archive)
try {
    $sha=[Security.Cryptography.SHA256]::Create()
    try {$hash=[BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','')} finally {$sha.Dispose()}
    if($hash -ne '@HASH@'){throw 'Archive checksum failed'}
    $stream.Position=0
    $dir=[IO.Directory]::CreateDirectory($Destination)
    if($dir.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked application folder'}
    $stage=Join-Path $dir.FullName ([Guid]::NewGuid().ToString('N'))
    $zip=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Read,$true)
    try {
        [IO.Compression.ZipFileExtensions]::ExtractToDirectory($zip,$stage)
        $files=Get-ChildItem -LiteralPath (Join-Path $stage 'AccessiMind OS') -Force
        foreach($item in $files){
            if(Test-Path -LiteralPath (Join-Path $dir.FullName $item.Name)){throw 'Application files exist'}
        }
        foreach($item in $files){Move-Item -LiteralPath $item.FullName -Destination $dir.FullName}
    } finally {
        $zip.Dispose()
        if((Split-Path $stage -Parent) -eq $dir.FullName -and (Split-Path $stage -Leaf) -match '^[a-f0-9]{32}$' -and (Test-Path -LiteralPath $stage)){
            Remove-Item -LiteralPath $stage -Recurse -Force
        }
    }
} finally {$stream.Dispose()}
