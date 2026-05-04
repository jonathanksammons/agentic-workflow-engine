param(
    [int]$Port = 8000,
    [string]$DockerImage = "ai-agent-platform"
)

$ErrorActionPreference = "Continue"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$PidFile = Join-Path $RepoRoot ".backend.pid"

function Stop-ProcessId {
    param([int]$ProcessId, [string]$Reason)

    $process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if (-not $process) {
        return $false
    }

    Write-Output "Stopping pid $ProcessId ($($process.ProcessName)) - $Reason"
    Stop-Process -Id $ProcessId -Force -ErrorAction SilentlyContinue
    return $true
}

if (Test-Path -LiteralPath $PidFile) {
    $rawPid = (Get-Content -Raw -LiteralPath $PidFile).Trim()
    $pidValue = 0
    if ([int]::TryParse($rawPid, [ref]$pidValue)) {
        [void](Stop-ProcessId -ProcessId $pidValue -Reason "pid file")
    }
    Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
}

try {
    Get-CimInstance Win32_Process -ErrorAction Stop |
        Where-Object {
            $_.Name -eq "python.exe" -and
            $_.CommandLine -like "*uvicorn*" -and
            $_.CommandLine -like "*app.main:app*"
        } |
        ForEach-Object {
            [void](Stop-ProcessId -ProcessId ([int]$_.ProcessId) -Reason "uvicorn app.main:app")
        }
}
catch {
    Write-Output "Could not inspect python command lines; continuing."
}

$connections = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue |
    Where-Object { $_.State -eq "Listen" }

foreach ($connection in $connections) {
    $process = Get-Process -Id $connection.OwningProcess -ErrorAction SilentlyContinue
    if ($process -and $process.ProcessName -in @("python", "python3", "uvicorn")) {
        [void](Stop-ProcessId -ProcessId $process.Id -Reason "listening on port $Port")
    }
}

$docker = Get-Command docker -ErrorAction SilentlyContinue
if ($docker) {
    try {
        $containerIds = docker ps --filter "ancestor=$DockerImage" --format "{{.ID}}" 2>$null
        foreach ($containerId in $containerIds) {
            if ($containerId) {
                Write-Output "Stopping Docker container $containerId from image $DockerImage"
                docker stop $containerId | Out-Null
            }
        }
    }
    catch {
        Write-Output "Docker is not available or not running; skipping Docker shutdown."
    }
}

$remaining = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue |
    Where-Object { $_.State -eq "Listen" }

if ($remaining) {
    Write-Output "Shutdown finished, but something is still listening on port ${Port}:"
    $remaining | Select-Object LocalAddress, LocalPort, State, OwningProcess | Format-Table | Out-String | Write-Output
}
else {
    Write-Output "All ai-agent-platform backend processes are stopped."
}
