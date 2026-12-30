# Package ATS Saathi source into ATS-Saathi.zip excluding caches, virtualenvs, node_modules, secrets, and local DBs.

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression.FileSystem

$Root = Split-Path -Parent $PSScriptRoot
$OutZip = Join-Path $Root "ATS-Saathi.zip"
$Staging = Join-Path $env:TEMP ("ats-saathi-stage-" + [Guid]::NewGuid().ToString("N"))

$ExcludeDirs = @(
    "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache",
    ".ruff_cache", "dist", "dev-dist", "playwright-report", "test-results", ".git"
)
$ExcludeFiles = @("ATS-Saathi.zip", ".env", "ats_saathi_local.db")

function Copy-FilteredTree {
    param([string]$Source, [string]$Destination)
    New-Item -ItemType Directory -Path $Destination -Force | Out-Null
    Get-ChildItem -Path $Source -Force | ForEach-Object {
        if ($_.PSIsContainer) {
            if ($ExcludeDirs -notcontains $_.Name) {
                Copy-FilteredTree -Source $_.FullName -Destination (Join-Path $Destination $_.Name)
            }
        } else {
            $ext = $_.Extension.ToLower()
            if ($ExcludeFiles -notcontains $_.Name -and $ext -notin @(".pyc", ".db", ".sqlite", ".sqlite3")) {
                Copy-Item -Path $_.FullName -Destination (Join-Path $Destination $_.Name) -Force
            }
        }
    }
}

try {
    Copy-FilteredTree -Source $Root -Destination $Staging
    if (Test-Path $OutZip) {
        Remove-Item $OutZip -Force
    }
    [System.IO.Compression.ZipFile]::CreateFromDirectory(
        $Staging,
        $OutZip,
        [System.IO.Compression.CompressionLevel]::Optimal,
        $false
    )
    $SizeKB = [Math]::Round((Get-Item $OutZip).Length / 1KB, 1)
    Write-Host "Created $OutZip ($SizeKB KB)"
}
finally {
    if (Test-Path $Staging) {
        Remove-Item $Staging -Recurse -Force -ErrorAction SilentlyContinue
    }
}
