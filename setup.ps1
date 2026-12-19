# One-time setup on Windows (PowerShell). Run from the project root.
$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\backend"
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\pip install -r requirements-dev.txt
.\.venv\Scripts\python -m scripts.seed_sample_data
Set-Location "$PSScriptRoot\frontend"
npm install
Write-Host "`nSetup complete. Optional semantic search: backend\.venv\Scripts\pip install -r backend\requirements-semantic.txt"
