param([int]$Port = 8080, [int]$FrontendPort = 5173, [switch]$BackendOnly, [switch]$NoReload)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$venvPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) { throw 'Chay .\setup.ps1 truoc.' }
$devArguments = @('dev.py', '--port', "$Port", '--frontend-port', "$FrontendPort")
if ($BackendOnly) { $devArguments += '--backend-only' }
if ($NoReload) { $devArguments += '--no-reload' }
& $venvPython @devArguments
exit $LASTEXITCODE
