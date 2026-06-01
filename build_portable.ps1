$ErrorActionPreference = 'Stop'

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$FrontendDir = Join-Path $RootDir 'frontend'
$BackendDir = Join-Path $RootDir 'backend'
$BuildDir = Join-Path $RootDir 'build'
$ReleaseDir = Join-Path $RootDir 'release\quiz-draw-portable'
$ExeDistDir = Join-Path $BuildDir 'dist'
$ExeWorkDir = Join-Path $BuildDir 'work'
$ExeSpecDir = Join-Path $BuildDir 'spec'

if (Test-Path -LiteralPath $ReleaseDir) {
  Remove-Item -LiteralPath $ReleaseDir -Recurse -Force
}
New-Item -ItemType Directory -Path $ReleaseDir -Force | Out-Null

Write-Host '[1/5] Build frontend dist'
Set-Location -LiteralPath $FrontendDir
if (-not (Test-Path -LiteralPath 'node_modules')) {
  npm install
}
npm run build

Write-Host '[2/5] Install backend packaging dependency'
Set-Location -LiteralPath $BackendDir
python -m pip install -r requirements.txt
python -m pip install pyinstaller

Write-Host '[3/5] Build backend executable'
if (Test-Path -LiteralPath $ExeDistDir) {
  Remove-Item -LiteralPath $ExeDistDir -Recurse -Force
}
if (Test-Path -LiteralPath $ExeWorkDir) {
  Remove-Item -LiteralPath $ExeWorkDir -Recurse -Force
}
if (Test-Path -LiteralPath $ExeSpecDir) {
  Remove-Item -LiteralPath $ExeSpecDir -Recurse -Force
}

python -m PyInstaller `
  --noconfirm `
  --clean `
  --onedir `
  --name quiz-draw `
  --distpath "$ExeDistDir" `
  --workpath "$ExeWorkDir" `
  --specpath "$ExeSpecDir" `
  --collect-submodules uvicorn `
  --collect-submodules fastapi `
  --collect-submodules starlette `
  --collect-submodules pydantic `
  --collect-submodules pydantic_core `
  --exclude-module PyQt5 `
  --exclude-module PySide6 `
  --exclude-module matplotlib `
  --exclude-module IPython `
  --exclude-module jupyter_client `
  --exclude-module zmq `
  "$BackendDir\portable_server.py"

$BuiltAppDir = Join-Path $ExeDistDir 'quiz-draw'
if (-not (Test-Path -LiteralPath $BuiltAppDir)) {
  throw "Build output missing: $BuiltAppDir"
}

Write-Host '[4/5] Assemble portable directory'
Copy-Item -Path (Join-Path $BuiltAppDir '*') -Destination $ReleaseDir -Recurse -Force
Copy-Item -LiteralPath "$BackendDir\data" -Destination (Join-Path $ReleaseDir 'data') -Recurse -Force
Copy-Item -LiteralPath "$FrontendDir\dist" -Destination (Join-Path $ReleaseDir 'web') -Recurse -Force

$StartBat = @"
@echo off
setlocal
set "ROOT=%~dp0"
start "" "http://127.0.0.1:39123"
"%ROOT%quiz-draw.exe"
endlocal
"@
Set-Content -LiteralPath (Join-Path $ReleaseDir 'start.bat') -Value $StartBat -Encoding ASCII

$Readme = @"
便携运行
1. 双击 start.bat
2. 浏览器打开 http://127.0.0.1:39123
3. 数据目录：data
"@
Set-Content -LiteralPath (Join-Path $ReleaseDir 'README.txt') -Value $Readme -Encoding UTF8

Write-Host '[5/5] Done'
Write-Host "Portable output: $ReleaseDir" -ForegroundColor Green