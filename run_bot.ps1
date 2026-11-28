# Keeps the bot alive: restarts it after a crash with exponential backoff,
# so a wrong token does not turn into a hundred attempts per minute.
# Logs: data/bot.log (rotated by the bot itself) and data/run.log (this script).

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$env:PYTHONIOENCODING = 'utf-8'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$runLog = Join-Path $PSScriptRoot 'data\run.log'

if (-not (Test-Path -LiteralPath $python)) {
    New-Item -ItemType Directory -Path (Split-Path $runLog) -Force | Out-Null
    Add-Content -LiteralPath $runLog -Value "venv python not found: $python" -Encoding utf8
    throw "venv python not found: $python"
}

$delay = 5

while ($true) {
    $started = Get-Date
    & $python -m sneaker_bot.main
    $code = $LASTEXITCODE
    $ran = ((Get-Date) - $started).TotalSeconds

    $line = '{0:yyyy-MM-dd HH:mm:ss}  exit {1}  uptime {2:N0}s' -f (Get-Date), $code, $ran
    Add-Content -LiteralPath $runLog -Value $line -Encoding utf8

    if ($ran -lt 30) {
        $delay = [Math]::Min($delay * 2, 300)
    } else {
        $delay = 5
    }

    Start-Sleep -Seconds $delay
}
