param(
    [Parameter(Mandatory = $true)][string]$ZipPath,
    [Parameter(Mandatory = $true)][string]$TargetPath,
    [Parameter(Mandatory = $true)][string]$RestartPath,
    [Parameter(Mandatory = $true)][int]$ProcessId
)

$ErrorActionPreference = "Stop"

for ($attempt = 0; $attempt -lt 120; $attempt++) {
    $process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if (-not $process) {
        break
    }
    Start-Sleep -Milliseconds 500
}

$zipItem = Get-Item -LiteralPath $ZipPath
$updateRoot = Join-Path $zipItem.Directory.FullName "expanded"
if (Test-Path -LiteralPath $updateRoot) {
    Remove-Item -LiteralPath $updateRoot -Recurse -Force
}

Expand-Archive -LiteralPath $ZipPath -DestinationPath $updateRoot -Force

$candidateRoot = Join-Path $updateRoot "ThreeOSFileManager"
if (-not (Test-Path -LiteralPath $candidateRoot)) {
    $directories = Get-ChildItem -LiteralPath $updateRoot -Directory
    if ($directories.Count -eq 1) {
        $candidateRoot = $directories[0].FullName
    } else {
        throw "Could not locate extracted ThreeOSFileManager application folder."
    }
}

if (Test-Path -LiteralPath $TargetPath) {
    Remove-Item -LiteralPath $TargetPath -Recurse -Force
}

Move-Item -LiteralPath $candidateRoot -Destination $TargetPath
Start-Process -FilePath $RestartPath
