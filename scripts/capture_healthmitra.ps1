<#
.SYNOPSIS
    Starts HealthMitra services (if not already running), verifies MongoDB and
    health endpoints, runs Playwright screenshot capture, updates README.md
    idempotently, and stops only the processes started by this script.

.EXAMPLE
    .\scripts\capture_healthmitra.ps1
    npm run screenshots
#>

[CmdletBinding()]
param(
    [string]$BackendUrl = "http://127.0.0.1:8000",
    [string]$FrontendUrl = "http://localhost:3000",
    [int]$BackendTimeoutSeconds = 45,
    [int]$FrontendTimeoutSeconds = 90,
    [switch]$SkipReadme
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $ProjectRoot "backend"
$FrontendDir = Join-Path $ProjectRoot "frontend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
$VenvUvicorn = Join-Path $BackendDir ".venv\Scripts\uvicorn.exe"
$BackendEnv = Join-Path $BackendDir ".env"
$ScreenshotsDir = Join-Path $ProjectRoot "docs\screenshots"
$PlaywrightSpec = Join-Path $ProjectRoot "tests\e2e\capture_screenshots.spec.js"
$ReadmeUpdater = Join-Path $ProjectRoot "scripts\update_readme_screenshots.mjs"
$LogsDir = Join-Path $ProjectRoot "docs\screenshots\.logs"

$StartedBackend = $null
$StartedFrontend = $null
$ExitCode = 0

function Write-Step([string]$Message) {
    Write-Host "`n==> $Message" -ForegroundColor Cyan
}

function Write-Ok([string]$Message) {
    Write-Host "    [OK] $Message" -ForegroundColor Green
}

function Write-Warn([string]$Message) {
    Write-Host "    [WARN] $Message" -ForegroundColor Yellow
}

function Write-Fail([string]$Message) {
    Write-Host "    [ERROR] $Message" -ForegroundColor Red
}

function Test-BackendHealth([string]$Url) {
    try {
        $resp = Invoke-RestMethod -Uri "$Url/api/health" -Method Get -TimeoutSec 4 -ErrorAction Stop
        return @{
            Reachable = $true
            Database  = [string]$resp.database
            Status    = [string]$resp.status
            Ai        = [string]$resp.ai_provider
            Version   = [string]$resp.version
        }
    } catch {
        return @{
            Reachable = $false
            Database  = "unreachable"
            Status    = "down"
            Ai        = ""
            Version   = ""
        }
    }
}

function Test-FrontendReady([string]$Url) {
    try {
        $resp = Invoke-WebRequest -Uri $Url -Method Get -TimeoutSec 4 -UseBasicParsing -ErrorAction Stop
        return ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 400)
    } catch {
        return $false
    }
}

function Stop-ProcessTree([System.Diagnostics.Process]$Proc, [string]$Label) {
    if ($null -eq $Proc) { return }
    try {
        if (-not $Proc.HasExited) {
            Write-Host "    Stopping $Label (PID $($Proc.Id))..." -ForegroundColor DarkGray
            & taskkill.exe /PID $Proc.Id /T /F 2>&1 | Out-Null
            Write-Ok "Stopped $Label started by this script."
        }
    } catch {
        Write-Warn "Could not cleanly stop $Label (PID $($Proc.Id)): $($_.Exception.Message)"
    }
}

try {
    Set-Location $ProjectRoot
    New-Item -ItemType Directory -Force -Path $ScreenshotsDir | Out-Null
    New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null

    Write-Step "1/6 Checking project prerequisites"

    if (-not (Test-Path $BackendEnv)) {
        throw "Missing backend environment file: $BackendEnv. Copy backend\.env.example to backend\.env and configure SECRET_KEY, ENCRYPTION_KEY, and MONGODB_URI."
    }
    Write-Ok "Found backend\.env"

    if (-not (Test-Path $VenvPython) -or -not (Test-Path $VenvUvicorn)) {
        throw "Missing backend virtual environment at backend\.venv. Create it and run: pip install -r backend\requirements.txt"
    }
    Write-Ok "Found backend\.venv (Python & Uvicorn)"

    if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
        throw "Missing frontend\node_modules. Run: cd frontend; npm install --legacy-peer-deps"
    }
    Write-Ok "Found frontend\node_modules"

    if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
        throw "Node.js is not installed or not on PATH."
    }
    Write-Ok ("Node.js " + (& node -v))

    $PlaywrightBin = Join-Path $ProjectRoot "node_modules\.bin\playwright.cmd"
    if (-not (Test-Path $PlaywrightBin)) {
        throw "Playwright is not installed at root. Run: npm install"
    }
    Write-Ok "Found @playwright/test"

    if (-not (Test-Path $PlaywrightSpec)) {
        throw "Missing Playwright spec: $PlaywrightSpec"
    }
    Write-Ok "Found tests\e2e\capture_screenshots.spec.js"

    # ── 2. Verify MongoDB connectivity directly before starting backend ──
    Write-Step "2/6 Checking MongoDB database connectivity"
    $MongoCheckCode = @'
import sys
from pathlib import Path
from pymongo import MongoClient

env_map = {}
env_path = Path(sys.argv[1])
for raw in env_path.read_text(encoding="utf-8").splitlines():
    line = raw.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    k, v = line.split("=", 1)
    env_map[k.strip()] = v.strip().strip('"').strip("'")

uri = env_map.get("MONGODB_URI", "mongodb://localhost:27017")
try:
    client = MongoClient(uri, serverSelectionTimeoutMS=4000)
    client.admin.command("ping")
    client.close()
    print("MONGO_OK")
except Exception as exc:
    print("MONGO_FAIL:" + type(exc).__name__)
    sys.exit(2)
'@
    $MongoOut = $MongoCheckCode | & $VenvPython - $BackendEnv 2>&1
    if ($LASTEXITCODE -ne 0 -or ($MongoOut -notmatch "MONGO_OK")) {
        throw "MongoDB is not reachable using MONGODB_URI in backend\.env ($MongoOut). Start MongoDB service or verify your Atlas connection before capturing screenshots."
    }
    Write-Ok "MongoDB ping succeeded"

    # ── 3. Reuse or start backend ──
    Write-Step "3/6 Ensuring FastAPI backend is running ($BackendUrl)"
    $Health = Test-BackendHealth $BackendUrl
    if ($Health.Reachable -and $Health.Database -eq "connected") {
        Write-Ok "Reusing running backend (v$($Health.Version), db=$($Health.Database), ai=$($Health.Ai))"
    } elseif ($Health.Reachable) {
        throw "Backend at $BackendUrl responded but database status is '$($Health.Database)'. Fix DB connectivity and retry."
    } else {
        $BackendOutLog = Join-Path $LogsDir "backend.out.log"
        $BackendErrLog = Join-Path $LogsDir "backend.err.log"
        $UriObj = [System.Uri]$BackendUrl
        $BHost = $UriObj.Host
        $BPort = $UriObj.Port

        $StartedBackend = Start-Process `
            -FilePath $VenvUvicorn `
            -ArgumentList @("app.main:app", "--host", $BHost, "--port", "$BPort") `
            -WorkingDirectory $BackendDir `
            -RedirectStandardOutput $BackendOutLog `
            -RedirectStandardError $BackendErrLog `
            -WindowStyle Hidden `
            -PassThru

        Write-Host "    Started backend process (PID $($StartedBackend.Id)). Waiting for /api/health..."
        $Deadline = (Get-Date).AddSeconds($BackendTimeoutSeconds)
        $Ready = $false
        while ((Get-Date) -lt $Deadline) {
            if ($StartedBackend.HasExited) {
                throw "Backend exited prematurely (exit code $($StartedBackend.ExitCode)). Check $BackendErrLog"
            }
            $Health = Test-BackendHealth $BackendUrl
            if ($Health.Reachable -and $Health.Database -eq "connected") {
                $Ready = $true
                break
            }
            Start-Sleep -Seconds 1
        }
        if (-not $Ready) {
            throw "Timed out waiting for backend at $BackendUrl/api/health after ${BackendTimeoutSeconds}s. Check $BackendErrLog"
        }
        Write-Ok "Backend ready (v$($Health.Version), db=$($Health.Database), ai=$($Health.Ai))"
    }

    # ── 4. Reuse or start frontend ──
    Write-Step "4/6 Ensuring React frontend is running ($FrontendUrl)"
    if (Test-FrontendReady $FrontendUrl) {
        Write-Ok "Reusing running frontend at $FrontendUrl"
    } else {
        $FrontendOutLog = Join-Path $LogsDir "frontend.out.log"
        $FrontendErrLog = Join-Path $LogsDir "frontend.err.log"
        $PrevBrowser = $env:BROWSER
        $env:BROWSER = "none"
        try {
            $StartedFrontend = Start-Process `
                -FilePath "cmd.exe" `
                -ArgumentList @("/c", "npm", "start") `
                -WorkingDirectory $FrontendDir `
                -RedirectStandardOutput $FrontendOutLog `
                -RedirectStandardError $FrontendErrLog `
                -WindowStyle Hidden `
                -PassThru
        } finally {
            $env:BROWSER = $PrevBrowser
        }

        Write-Host "    Started frontend process (PID $($StartedFrontend.Id)). Waiting for HTTP 200..."
        $Deadline = (Get-Date).AddSeconds($FrontendTimeoutSeconds)
        $Ready = $false
        while ((Get-Date) -lt $Deadline) {
            if ($StartedFrontend.HasExited) {
                throw "Frontend exited prematurely (exit code $($StartedFrontend.ExitCode)). Check $FrontendErrLog"
            }
            if (Test-FrontendReady $FrontendUrl) {
                $Ready = $true
                break
            }
            Start-Sleep -Seconds 2
        }
        if (-not $Ready) {
            throw "Timed out waiting for frontend at $FrontendUrl after ${FrontendTimeoutSeconds}s. Check $FrontendErrLog"
        }
        Write-Ok "Frontend ready at $FrontendUrl"
    }

    # ── 5. Run Playwright screenshot capture ──
    Write-Step "5/6 Running Playwright screenshot automation"
    $env:HEALTHMITRA_FRONTEND_URL = $FrontendUrl
    $env:HEALTHMITRA_BACKEND_URL = $BackendUrl
    & $PlaywrightBin test "tests/e2e/capture_screenshots.spec.js"
    if ($LASTEXITCODE -ne 0) {
        throw "Playwright screenshot run failed with exit code $LASTEXITCODE."
    }
    Write-Ok "Playwright finished successfully"

    # ── 6. Update README.md idempotently ──
    if (-not $SkipReadme) {
        Write-Step "6/6 Updating README.md screenshot gallery"
        & node $ReadmeUpdater
        if ($LASTEXITCODE -ne 0) {
            throw "README updater failed with exit code $LASTEXITCODE."
        }
        Write-Ok "README.md updated without duplicating sections"
    } else {
        Write-Step "6/6 Skipping README.md update (-SkipReadme specified)"
    }

    Write-Host "`nHealthMitra screenshot automation completed successfully." -ForegroundColor Green
} catch {
    Write-Fail $_.Exception.Message
    $ExitCode = 1
} finally {
    Stop-ProcessTree -Proc $StartedFrontend -Label "frontend dev server"
    Stop-ProcessTree -Proc $StartedBackend -Label "backend API server"
}

exit $ExitCode
