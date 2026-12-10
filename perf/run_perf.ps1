<#
.SYNOPSIS
    Reproduce the CampusShop performance runs (Task 9).

.DESCRIPTION
    Starts a local CampusShop instance, then runs the smoke, load and stress
    profiles with Locust. Results (CSV + HTML) and server logs are written to
    reports/perf/. The server is always stopped at the end.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File perf/run_perf.ps1
#>
param(
    [string]$BaseUrl = "http://127.0.0.1:5000",
    [switch]$SkipSmoke
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root

$reportDir = Join-Path $root "reports\perf"
New-Item -ItemType Directory -Force -Path $reportDir | Out-Null
$rssLog = Join-Path $reportDir "rss.log"
Remove-Item -LiteralPath $rssLog -ErrorAction SilentlyContinue

$python = Join-Path $root ".venv\Scripts\python.exe"
$locust = Join-Path $root ".venv\Scripts\locust.exe"
$env:PYTHONPATH = Join-Path $root "src"

$serverOut = Join-Path $reportDir "server.out.log"
$serverErr = Join-Path $reportDir "server.err.log"
$server = Start-Process -FilePath $python -ArgumentList "-m", "campusshop" `
    -WorkingDirectory $root -PassThru -NoNewWindow `
    -RedirectStandardOutput $serverOut -RedirectStandardError $serverErr

$script:serverPid = $server.Id

function Get-RssMb {
    $proc = Get-Process -Id $script:serverPid -ErrorAction SilentlyContinue
    if ($null -eq $proc) { return "stopped" }
    return [math]::Round($proc.WorkingSet64 / 1MB, 1)
}

function Invoke-Profile {
    param([string]$Profile, [string]$Tag)
    $env:PERF_PROFILE = $Profile
    & $locust -f "perf/locustfile.py" --headless --host $BaseUrl `
        --csv (Join-Path $reportDir $Tag) --csv-full-history `
        --html (Join-Path $reportDir "$Tag.html") `
        --only-summary --loglevel WARNING
    # Locust returns non-zero when any request failed, which is expected under
    # stress; the CSV is the source of truth, so only a missing file is fatal.
    $exitCode = $LASTEXITCODE
    $statsFile = Join-Path $reportDir "${Tag}_stats.csv"
    if (-not (Test-Path -LiteralPath $statsFile)) {
        throw "Locust profile '$Profile' produced no stats (exit $exitCode)"
    }
    $rss = Get-RssMb
    Add-Content -Path $rssLog -Value ("{0},{1},{2},{3}" -f (Get-Date -Format o), $Tag, $rss, $exitCode)
    Write-Output "profile=$Tag rss_mb=$rss locust_exit=$exitCode"
}

try {
    $healthy = $false
    for ($i = 0; $i -lt 60; $i++) {
        try {
            $health = Invoke-RestMethod "$BaseUrl/health" -TimeoutSec 2
            if ($health.status -eq "ok") { $healthy = $true; break }
        } catch { }
        Start-Sleep -Milliseconds 500
    }
    if (-not $healthy) { throw "CampusShop did not become healthy at $BaseUrl" }

    # The venv python.exe is a launcher that spawns the real interpreter; memory
    # must be sampled from the child that actually serves requests.
    $child = Get-CimInstance Win32_Process -Filter "ParentProcessId = $($server.Id)" `
        -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -ne $child) { $script:serverPid = [int]$child.ProcessId }

    $rssStart = Get-RssMb
    Add-Content -Path $rssLog -Value ("{0},start,{1},-" -f (Get-Date -Format o), $rssStart)

    if (-not $SkipSmoke) { Invoke-Profile -Profile "smoke" -Tag "smoke" }
    Invoke-Profile -Profile "load" -Tag "load"
    Invoke-Profile -Profile "stress" -Tag "stress"
}
finally {
    if (Get-Process -Id $script:serverPid -ErrorAction SilentlyContinue) {
        Stop-Process -Id $script:serverPid -Force
    }
    if (Get-Process -Id $server.Id -ErrorAction SilentlyContinue) {
        Stop-Process -Id $server.Id -Force
    }
}
