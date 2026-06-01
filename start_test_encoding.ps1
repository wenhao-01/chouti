param(
  [switch]$Check
)

$ErrorActionPreference = 'Stop'
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RootDir 'backend'
$FrontendDir = Join-Path $RootDir 'frontend'
$BackendPort = 39123
$FrontendPort = 5173

function Test-Dependency {
  param([string]$Name)
  $found = Get-Command $Name -ErrorAction SilentlyContinue
  return $null -ne $found
}

if (-not (Test-Path -LiteralPath $BackendDir)) {
  Write-Host "[ERROR] Missing directory: $BackendDir" -ForegroundColor Red
  exit 1
}

if (-not (Test-Path -LiteralPath $FrontendDir)) {
  Write-Host "[ERROR] Missing directory: $FrontendDir" -ForegroundColor Red
  exit 1
}

if (-not (Test-Dependency 'python')) {
  Write-Host '[ERROR] python not found in PATH' -ForegroundColor Red
  exit 1
}

if (-not (Test-Dependency 'npm')) {
  Write-Host '[ERROR] npm not found in PATH' -ForegroundColor Red
  exit 1
}

if ($Check) {
  Write-Host '[OK] Environment check passed' -ForegroundColor Green
  Write-Host "[Backend Port] $BackendPort"
  Write-Host "[Frontend Port] $FrontendPort"
  exit 0
}

$backendCmd = "Set-Location -LiteralPath '$BackendDir'; python -m pip install -r requirements.txt; python -m uvicorn app.main:app --reload --host 0.0.0.0 --port $BackendPort"
$frontendCmd = "Set-Location -LiteralPath '$FrontendDir'; if (-not (Test-Path -LiteralPath 'node_modules')) { npm install }; npm run dev:lan"

function Get-LocalIPv4 {
  try {
    $ipv4 = [System.Net.Dns]::GetHostAddresses([System.Net.Dns]::GetHostName()) |
      Where-Object { $_.AddressFamily -eq [System.Net.Sockets.AddressFamily]::InterNetwork -and -not $_.IPAddressToString.StartsWith('127.') } |
      Select-Object -First 1

    if ($ipv4) {
      return $ipv4.IPAddressToString
    }
  }
  catch {
    return $null
  }

  return $null
}

Write-Host "[1/2] Start backend on $BackendPort"
Start-Process -FilePath 'powershell' -ArgumentList '-NoExit', '-Command', $backendCmd -WindowStyle Normal

Start-Sleep -Seconds 2

Write-Host "[2/2] Start frontend on $FrontendPort"
Start-Process -FilePath 'powershell' -ArgumentList '-NoExit', '-Command', $frontendCmd -WindowStyle Normal

$localIPv4 = Get-LocalIPv4

Write-Host ''
Write-Host "[DONE] Local: http://127.0.0.1:$FrontendPort" -ForegroundColor Green
if ($localIPv4) {
  Write-Host "[DONE] LAN:   http://${localIPv4}:$FrontendPort" -ForegroundColor Green
}
else {
  Write-Host '[DONE] LAN:   use ipconfig to find local IPv4 and open the LAN URL' -ForegroundColor Yellow
}
Write-Host 'Tip: close the two new windows to stop services'

