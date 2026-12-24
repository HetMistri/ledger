# TreatyLedger dev-mode start script (PowerShell)
# All tech choices: Recommended — pending final approval.

$ErrorActionPreference = "Stop"
$rootDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$jobs = @()

function Cleanup-Jobs {
  Write-Host "`n==> Shutting down TreatyLedger dev services..."
  foreach ($job in $jobs) {
    if ($job.State -eq 'Running') { Stop-Job $job -ErrorAction SilentlyContinue }
    Remove-Job $job -ErrorAction SilentlyContinue
  }
  Write-Host "==> TreatyLedger dev services stopped."
}

trap { Cleanup-Jobs }

Write-Host "==> Starting TreatyLedger (dev mode)"

# --- Backend (background job) ---
Write-Host "==> Starting backend (port 8000)..."
$backendJob = Start-Job -ScriptBlock {
  $rootDir = $using:rootDir
  Push-Location "$rootDir/backend"
  uv sync
  uv run alembic upgrade head
  uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
} -Name "treaty-ledger-backend"
$jobs += $backendJob

Start-Sleep -Seconds 3

# --- Frontend (foreground) ---
Write-Host "==> Starting frontend (port 5173)..."
Push-Location "$rootDir/frontend"
npm install
npm run dev

Cleanup-Jobs
