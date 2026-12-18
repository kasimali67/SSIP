<#
.SYNOPSIS
  Start the EnigmaDoc round 1 demo: backend (:8000) and frontend (:3000), demo profile.

.DESCRIPTION
  Sets APP_PROFILE=demo and FEATURE_PRESET=round1 for these two processes only (process
  environment; backend/.env is not read or changed by this script). Builds the frontend
  if there is no production build, starts both servers, waits until both answer, prints
  what the backend reports (profile, AI chain, saved demo answers) and opens the browser.
  Logs go to .tmp/demo-backend.log and .tmp/demo-frontend.log; stop with scripts/stop-demo.ps1.

.PARAMETER Offline
  Rehearsal without AI providers (DEMO_OFFLINE=true): answers come from the saved demo
  outputs in backend/data/demo_cache, document reading from Tesseract or the demo fixture.

.PARAMETER GroqFirst
  Ask Groq first and Gemini second (LLM_PRIMARY=groq, LLM_FALLBACK=gemini), for days when
  Gemini is slow. Document reading still uses Gemini vision.

.PARAMETER Record
  Save every live answer as a demo output (DEMO_CACHE_RECORD=true), for
  backend/scripts/record_demo_cache.py --record. Restart without -Record afterwards.

.PARAMETER Restart
  Stop whatever is listening on ports 8000 and 3000 first.

.PARAMETER Rebuild
  Rebuild the frontend even if a build exists (needed after code changes).

.PARAMETER NoBrowser
  Do not open the browser.

.PARAMETER Preset
  round1 (default, the frozen round 1 feature set) or round2 (adds eligibility, feedback,
  practice PDF, tracker, installable app, streaming, Impact page). Only FEATURE_PRESET for
  these two processes changes; backend/.env is not touched.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\start-demo.ps1
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\start-demo.ps1 -Offline -Restart
#>
[CmdletBinding()]
param(
    [switch]$Offline,
    [switch]$GroqFirst,
    [switch]$Record,
    [switch]$Restart,
    [switch]$Rebuild,
    [switch]$NoBrowser,
    [ValidateSet("round1", "round2")]
    [string]$Preset = "round1"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$TmpDir = Join-Path $Root ".tmp"
$Python = Join-Path $Backend ".venv\Scripts\python.exe"
$BackendUrl = "http://127.0.0.1:8000"
$FrontendUrl = "http://localhost:3000"

function Write-Step([string]$Text) { Write-Host "==> $Text" -ForegroundColor Cyan }

function Get-PortOwner([int]$Port) {
    Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
}

function Wait-Url([string]$Url, [int]$Seconds) {
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        try {
            Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3 | Out-Null
            return $true
        } catch {
            Start-Sleep -Milliseconds 800
        }
    }
    return $false
}

if (-not (Test-Path $Python)) { throw "Backend virtual environment not found at $Python. See README (backend set-up)." }
if (-not (Test-Path (Join-Path $Frontend "node_modules"))) { throw "frontend/node_modules missing: run 'cd frontend; npm install; cd ..' once." }
New-Item -ItemType Directory -Force -Path $TmpDir | Out-Null

foreach ($port in 8000, 3000) {
    $owner = Get-PortOwner $port
    if ($owner) {
        if (-not $Restart) { throw "Port $port is already in use (process $($owner.OwningProcess)). Run scripts\stop-demo.ps1, or add -Restart." }
        Write-Step "Stopping process $($owner.OwningProcess) on port $port"
        Stop-Process -Id $owner.OwningProcess -Force
        Start-Sleep -Milliseconds 500
    }
}

# Demo settings for the two child processes only.
$env:APP_PROFILE = "demo"
$env:FEATURE_PRESET = $Preset
$env:DEMO_CACHE_RECORD = if ($Record) { "true" } else { "false" }
$env:DEMO_OFFLINE = if ($Offline) { "true" } else { "false" }
if ($GroqFirst) {
    $env:LLM_PRIMARY = "groq"
    $env:LLM_FALLBACK = "gemini"
}
$env:NEXT_PUBLIC_APP_PROFILE = "demo"
$env:NEXT_PUBLIC_FEATURE_PRESET = $Preset

# NEXT_PUBLIC_* values are fixed at build time, so a build made for the other preset is rebuilt.
$PresetMarker = Join-Path $Frontend ".next\enigmadoc-preset.txt"
$BuiltPreset = if (Test-Path $PresetMarker) { (Get-Content $PresetMarker -Raw).Trim() } else { "" }
if ($Rebuild -or -not (Test-Path (Join-Path $Frontend ".next\BUILD_ID")) -or $BuiltPreset -ne $Preset) {
    Write-Step "Building the frontend for preset $Preset (about a minute)"
    & npm.cmd --prefix $Frontend run build
    if ($LASTEXITCODE -ne 0) { throw "Frontend build failed." }
    Set-Content -Path $PresetMarker -Value $Preset -Encoding ascii
}

Write-Step "Starting the backend on :8000"
$backendProcess = Start-Process -FilePath $Python -ArgumentList "-m", "uvicorn", "app.main:app", "--port", "8000" `
    -WorkingDirectory $Backend -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $TmpDir "demo-backend.out.log") -RedirectStandardError (Join-Path $TmpDir "demo-backend.log")

Write-Step "Starting the frontend on :3000"
$frontendProcess = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "start", "--", "-p", "3000" `
    -WorkingDirectory $Frontend -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $TmpDir "demo-frontend.log") -RedirectStandardError (Join-Path $TmpDir "demo-frontend.err.log")

Set-Content -Path (Join-Path $TmpDir "demo-pids.txt") -Value @($backendProcess.Id, $frontendProcess.Id) -Encoding ascii

Write-Step "Waiting for both servers (up to 90 s; the first start loads the language model)"
if (-not (Wait-Url "$BackendUrl/health" 90)) { throw "Backend did not answer. See .tmp\demo-backend.log" }
if (-not (Wait-Url $FrontendUrl 90)) { throw "Frontend did not answer. See .tmp\demo-frontend.log" }

$health = Invoke-RestMethod -Uri "$BackendUrl/health" -TimeoutSec 5
Write-Host ""
Write-Host "EnigmaDoc demo is running" -ForegroundColor Green
Write-Host ("  Profile / preset : {0} / {1}" -f $health.profile, $health.preset)
Write-Host ("  AI answers       : {0}" -f ($health.providers.llm_chain -join " -> "))
Write-Host ("  Document reading : {0}" -f ($health.providers.ocr_chain -join " -> "))
Write-Host ("  Saved answers    : {0}" -f $health.demo_cache_entries)
Write-Host ("  Knowledge chunks : {0}" -f $health.index_size)
if ($health.demo_offline) { Write-Host "  OFFLINE rehearsal: no AI provider is called" -ForegroundColor Yellow }
if ($Record) { Write-Host "  RECORDING: live answers are saved to backend/data/demo_cache" -ForegroundColor Yellow }
Write-Host "  Open $FrontendUrl   (stop: scripts\stop-demo.ps1)"

if (-not $NoBrowser) { Start-Process $FrontendUrl }
