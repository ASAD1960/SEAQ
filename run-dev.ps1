# Starts the SEAQ API and frontend in separate PowerShell windows.
if (-not $env:SEAQ_ADMIN_TOKEN -and $env:ATLAS_ADMIN_TOKEN) {
    $env:SEAQ_ADMIN_TOKEN = $env:ATLAS_ADMIN_TOKEN
}
if (-not $env:SEAQ_ADMIN_TOKEN) {
    $env:SEAQ_ADMIN_TOKEN = "dev-token-change-me"
}

Start-Process powershell -ArgumentList "-NoExit","-Command","Set-Location '$PSScriptRoot\backend'; .\.venv\Scripts\uvicorn app.main:app --reload --port 8000"
Start-Process powershell -ArgumentList "-NoExit","-Command","Set-Location '$PSScriptRoot\frontend'; npm.cmd run dev"

Write-Host "SEAQ UI: http://localhost:3000"
Write-Host "API docs: http://localhost:8000/docs"
Write-Host "Admin token: $env:SEAQ_ADMIN_TOKEN"