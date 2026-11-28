# Starts the bot at logon, but only when the laptop is plugged in.
# On battery nothing runs, so a day at school costs no charge.

$ErrorActionPreference = 'Continue'
$root = $PSScriptRoot
$log = Join-Path $root 'data\autostart.log'

New-Item -ItemType Directory -Path (Split-Path $log) -Force | Out-Null
function Say([string]$text) {
    $line = '{0:yyyy-MM-dd HH:mm:ss}  {1}' -f (Get-Date), $text
    Add-Content -LiteralPath $log -Value $line -Encoding utf8
}

$battery = Get-CimInstance -ClassName Win32_Battery -ErrorAction SilentlyContinue | Select-Object -First 1
if ($battery -and $battery.BatteryStatus -ne 2) {
    # 2 means "running on AC power"; anything else is a battery.
    Say "skip: on battery (status $($battery.BatteryStatus))"
    exit 0
}
Say 'on AC power, ensuring the bot is up'

$engine = docker info --format '{{.ServerVersion}}' 2>$null
if (-not $engine) {
    $desktop = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\Docker Desktop.exe'
    if (-not (Test-Path -LiteralPath $desktop)) {
        Say "docker desktop not found at $desktop"
        exit 1
    }
    Say 'starting Docker Desktop'
    Start-Process -FilePath $desktop
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        Start-Sleep -Seconds 5
        $engine = docker info --format '{{.ServerVersion}}' 2>$null
        if ($engine) { break }
    }
}

if (-not $engine) {
    Say 'docker engine did not start in time'
    exit 1
}

Set-Location -LiteralPath $root
$output = docker compose up -d 2>&1
Say ("compose up: " + ($output -join ' | '))
Say 'done'
