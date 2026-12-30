# Start ATS Saathi locally (Backend + Frontend) on Windows PowerShell

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "Starting ATS Saathi Backend on http://127.0.0.1:8000 ..."
$BackendJob = Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\backend'; python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000" -PassThru

Write-Host "Starting ATS Saathi Frontend on http://localhost:5173 ..."
$FrontendJob = Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\frontend'; npm run dev" -PassThru

Write-Host "Launched backend PID $($BackendJob.Id) and frontend PID $($FrontendJob.Id)."
Write-Host "Open http://localhost:5173 in your browser."
