<#
  Intervox local launcher (Windows).

    .\scripts\dev-local.ps1 up       Postgres + API + eval worker + agent + web
    .\scripts\dev-local.ps1 down     stop everything this started
    .\scripts\dev-local.ps1 status   what is listening and what is running

  Postgres runs in Docker; the rest run natively from their venvs.
  Env comes from .env. Nothing secret is printed.
#>
param([ValidateSet("up", "down", "status")] [string]$Action = "up")

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$pidDir = Join-Path $root ".dev-pids"
$logDir = Join-Path $root ".dev-logs"
New-Item -ItemType Directory -Force -Path $pidDir, $logDir | Out-Null

function Load-Env {
    # .env holds the secrets; export it into THIS process so every child inherits it.
    Get-Content (Join-Path $root ".env") -Encoding utf8 | ForEach-Object {
        if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$') {
            Set-Item -Path "env:$($Matches[1])" -Value $Matches[2]
        }
    }
}

function Test-Port([int]$Port) {
    [bool](Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
}

# Start a program with cmd.exe doing the redirection: the child inherits our env,
# and its output lands in the log even when it buffers.
function Start-App($Name, $WorkDir, $Command) {
    $pidFile = Join-Path $pidDir "$Name.pid"
    if (Test-Path $pidFile) {
        $old = Get-Content $pidFile
        if (Get-Process -Id $old -ErrorAction SilentlyContinue) {
            Write-Host "  $Name already running (pid $old)"
            return
        }
        Remove-Item $pidFile -Force
    }
    $log = Join-Path $logDir "$Name.log"
    $p = Start-Process -FilePath "cmd.exe" `
        -ArgumentList "/c", "$Command > `"$log`" 2>&1" `
        -WorkingDirectory $WorkDir -WindowStyle Hidden -PassThru
    Set-Content -Path $pidFile -Value $p.Id
    Write-Host "  $Name (pid $($p.Id)) -> $log"
}

switch ($Action) {
    "up" {
        Load-Env
        $env:PYTHONUNBUFFERED = "1"

        $compose = Join-Path $root "docker-compose.yml"
        Write-Host "Postgres..."
        docker compose -f $compose up -d db | Out-Null
        for ($i = 0; $i -lt 30; $i++) {
            if ((docker exec intervox-db-1 pg_isready -U intervox 2>$null) -match "accepting") { break }
            Start-Sleep -Milliseconds 700
        }
        Write-Host "  ready on localhost:5432"

        Write-Host "LiveKit (self-hosted)..."
        docker compose -f $compose up -d livekit | Out-Null
        $lkOk = $false
        for ($i = 0; $i -lt 40; $i++) {
            try {
                if ((Invoke-WebRequest "http://localhost:7880/" -TimeoutSec 2 -UseBasicParsing).Content -match "OK") { $lkOk = $true; break }
            } catch {}
            Start-Sleep -Milliseconds 800
        }
        if ($lkOk) { Write-Host "  ready on ws://localhost:7880" }
        else { Write-Host "  LiveKit did not answer; the agent will not register" }

        $apiDir = Join-Path $root "services\api"
        $agentDir = Join-Path $root "services\agent"
        $webDir = Join-Path $root "apps\web"

        Write-Host "Services..."
        Start-App "api" $apiDir ".venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
        Start-App "eval-worker" $apiDir ".venv\Scripts\python.exe -m app.eval.poll"
        Start-App "agent" $agentDir ".venv\Scripts\python.exe -m agent.main start"

        $env:API_URL = "http://127.0.0.1:8000"
        Start-App "web" $webDir "corepack pnpm dev"

        Write-Host ""
        Write-Host "Waiting" -NoNewline
        for ($i = 0; $i -lt 90; $i++) {
            if ((Test-Port 3000) -and (Test-Port 8000)) { break }
            Start-Sleep -Seconds 1
            if ($i % 5 -eq 0) { Write-Host "." -NoNewline }
        }
        Write-Host ""

        if (Test-Port 3000) {
            Write-Host ""
            Write-Host "  Candidate  http://localhost:3000/i/<invite-token>"
            Write-Host "  Recruiter  http://localhost:3000/recruiter/sign-in"
            Write-Host "  Logs       .dev-logs\"
        } else {
            Write-Host "  Web did not start; see .dev-logs\web.log"
        }
    }
    "down" {
        Get-ChildItem $pidDir -Filter *.pid -ErrorAction SilentlyContinue | ForEach-Object {
            $procId = Get-Content $_.FullName
            if (Get-Process -Id $procId -ErrorAction SilentlyContinue) {
                taskkill /PID $procId /T /F 2>$null | Out-Null
                Write-Host "  stopped $($_.BaseName)"
            }
            Remove-Item $_.FullName -Force
        }
        # the agent binds 8091; make sure nothing is left on it
        Get-NetTCPConnection -LocalPort 8091 -State Listen -ErrorAction SilentlyContinue |
            ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
        docker compose -f (Join-Path $root "docker-compose.yml") stop db livekit | Out-Null
        Write-Host "  stopped Postgres and LiveKit"
    }
    "status" {
        foreach ($p in 3000, 8000, 5432, 7880, 8091) {
            Write-Host ("  port {0,-5} {1}" -f $p, $(if (Test-Port $p) { "listening" } else { "-" }))
        }
        Get-ChildItem $pidDir -Filter *.pid -ErrorAction SilentlyContinue | ForEach-Object {
            $procId = Get-Content $_.FullName
            $alive = [bool](Get-Process -Id $procId -ErrorAction SilentlyContinue)
            Write-Host ("  {0,-12} {1}" -f $_.BaseName, $(if ($alive) { "running (pid $procId)" } else { "stopped" }))
        }
    }
}
