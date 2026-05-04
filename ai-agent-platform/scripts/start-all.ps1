param(
    [int]$Port = 8000,
    [string]$HostName = "0.0.0.0",
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$VenvDir = Join-Path $RepoRoot ".venv"
$Python = Join-Path $VenvDir "Scripts\python.exe"
$EnvFile = Join-Path $RepoRoot ".env"
$EnvExample = Join-Path $RepoRoot ".env.example"
$PidFile = Join-Path $RepoRoot ".backend.pid"
$LogFile = Join-Path $RepoRoot "backend.log"
$ErrLogFile = Join-Path $RepoRoot "backend.err.log"

function Ensure-EnvFile {
    if (-not (Test-Path -LiteralPath $EnvFile)) {
        Copy-Item -LiteralPath $EnvExample -Destination $EnvFile
        Write-Host "Created .env from .env.example"
    }

    $content = Get-Content -Raw -LiteralPath $EnvFile
    if ($content -notmatch "(?m)^USE_MOCK_LLM=") {
        Set-Content -LiteralPath $EnvFile -Value ("USE_MOCK_LLM=true`r`n" + $content) -NoNewline
        Write-Host "Added USE_MOCK_LLM=true to .env"
        $content = Get-Content -Raw -LiteralPath $EnvFile
    }

    $defaults = [ordered]@{
        "APP_DB_PATH" = "data/platform.db"
        "RATE_LIMIT_BACKEND" = "redis"
        "REDIS_URL" = "redis://localhost:6379/0"
        "RATE_LIMIT_WINDOW_SECONDS" = "60"
        "RATE_LIMIT_MAX_REQUESTS" = "120"
    }

    foreach ($key in $defaults.Keys) {
        if ($content -notmatch "(?m)^$key=") {
            Add-Content -LiteralPath $EnvFile -Value "$key=$($defaults[$key])"
            Write-Host "Added $key to .env"
            $content = Get-Content -Raw -LiteralPath $EnvFile
        }
    }
}

function Ensure-Venv {
    if (-not (Test-Path -LiteralPath $Python)) {
        Write-Host "Creating virtual environment..."
        python -m venv $VenvDir
    }

    if (-not (Test-Path -LiteralPath $Python)) {
        throw "Virtual environment python was not found at $Python"
    }

    if (-not $SkipInstall) {
        Write-Host "Installing dependencies..."
        & $Python -m pip install -r (Join-Path $RepoRoot "requirements.txt") | Out-Null
    }
}

function Stop-Existing {
    $stopScript = Join-Path $PSScriptRoot "stop-all.ps1"
    if (Test-Path -LiteralPath $stopScript) {
        & $stopScript -Port $Port
    }
}

function Start-Backend {
    Write-Host "Starting backend on http://127.0.0.1:$Port ..."
    $process = Start-Process `
        -FilePath $Python `
        -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", $HostName, "--port", "$Port") `
        -WorkingDirectory $RepoRoot `
        -WindowStyle Hidden `
        -RedirectStandardOutput $LogFile `
        -RedirectStandardError $ErrLogFile `
        -PassThru

    Set-Content -LiteralPath $PidFile -Value $process.Id
    Write-Host "Backend started with pid $($process.Id)"
}

function Wait-ForHealth {
    $urls = @("http://127.0.0.1:$Port/health", "http://localhost:$Port/health")
    for ($attempt = 1; $attempt -le 20; $attempt++) {
        foreach ($url in $urls) {
            try {
                $response = Invoke-RestMethod -Uri $url -TimeoutSec 2
                if ($response.status -eq "ok") {
                    Write-Host "Health check passed: $url"
                    return
                }
            }
            catch {
                # Retry below.
            }
        }
        Start-Sleep -Milliseconds 500
    }

    Write-Host "Backend did not pass health check. Last stderr lines:"
    if (Test-Path -LiteralPath $ErrLogFile) {
        Get-Content -Tail 40 -LiteralPath $ErrLogFile
    }
    throw "Backend failed health check"
}

Ensure-EnvFile
Ensure-Venv
Stop-Existing
Start-Backend
Wait-ForHealth
Write-Host "Backend is ready at http://127.0.0.1:$Port"
Write-Host "GUI is ready at http://127.0.0.1:$Port/ui"
