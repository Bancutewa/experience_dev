param([ValidateSet('GPU','CPU')][string]$Device='GPU')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$taskPython=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if(-not(Test-Path $taskPython)){throw 'Chay setup.cmd truoc.'}
$torchIndex=if($Device -eq 'GPU'){'https://download.pytorch.org/whl/cu126'}else{'https://download.pytorch.org/whl/cpu'}
& $taskPython -m pip install 'torch==2.14.1' --index-url $torchIndex
if($LASTEXITCODE -ne 0){throw 'Cai PyTorch that bai'}
& $taskPython -m backend.download_yao_auto
if($LASTEXITCODE -ne 0){throw 'Tai STTN_AUTO Yao that bai'}
Write-Host 'STTN_AUTO Yao san sang. Chay run.cmd.'
