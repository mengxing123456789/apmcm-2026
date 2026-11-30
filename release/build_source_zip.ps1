# Build the complete repository archive used as a GitHub Release asset.
# GitHub also generates "Source code (zip)" automatically; this file is for
# people who want one named, versioned archive next to the four submission files.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $PSScriptRoot "v1.0.0\apmcm-2026-v1.0.0-source.zip"
Push-Location $root
try {
    git archive --format=zip --prefix=apmcm-2026/ --output $out HEAD
    Write-Host "wrote $out"
    Get-Item $out | Select-Object FullName, Length
} finally { Pop-Location }
