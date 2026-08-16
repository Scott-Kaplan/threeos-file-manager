$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
Set-Location $root

$distDir = Join-Path $root "dist"
$appDir = Join-Path $distDir "VaultPane"
$zipPath = Join-Path $distDir "VaultPane-windows.zip"

if (-not (Test-Path -LiteralPath $appDir)) {
    throw "Expected packaged app at $appDir. Build the Windows package first."
}

if (Test-Path -LiteralPath $zipPath) {
    Remove-Item -LiteralPath $zipPath -Force
}

Compress-Archive -Path $appDir -DestinationPath $zipPath -Force
Write-Output "Created: $zipPath"