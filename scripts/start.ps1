# One-command local starter for BHULADAJYU RIDE (Windows PowerShell)
param(
  [switch]$WebOnly,
  [switch]$SkipApps
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path ".env")) {
  Write-Host "Creating .env from .env.example (fill in real values before auth/file features)." -ForegroundColor Yellow
  Copy-Item ".env.example" ".env"
}

Write-Host "Starting PostgreSQL/PostGIS, FastAPI, and Worker via Docker Compose..." -ForegroundColor Cyan
docker compose up --build -d postgres api worker
if ($LASTEXITCODE -ne 0) {
  Write-Error "Docker failed to start. Make sure Docker Desktop is running."
  exit 1
}

Write-Host "Waiting for health check..." -ForegroundColor Cyan
for ($i = 0; $i -lt 20; $i++) {
  try {
    $res = Invoke-RestMethod -Uri "http://localhost:8000/healthz" -TimeoutSec 3
    if ($res.status -eq "ok") {
      Write-Host "Service ready at http://localhost:8000" -ForegroundColor Green
      break
    }
  } catch {
    Start-Sleep -Seconds 2
  }
}

if (-not $SkipApps) {
  Write-Host ""
  Write-Host "To start the apps in separate terminals:" -ForegroundColor Cyan
  Write-Host "  Web portal : npm --prefix apps/web run dev"
  if (-not $WebOnly) {
    Write-Host "  Passenger  : npm --prefix apps/passenger run start"
    Write-Host "  Driver     : npm --prefix apps/driver run start"
  }
}
