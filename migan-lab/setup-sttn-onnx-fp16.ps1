$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$taskPython=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if(-not(Test-Path $taskPython)){throw 'Chay setup.cmd truoc.'}
& $taskPython -m pip install 'onnx==1.23.2' 'onnxconverter-common==1.16.0'
if($LASTEXITCODE -ne 0){throw 'Cai converter that bai'}
& $taskPython -m backend.onnx_fp16
if($LASTEXITCODE -ne 0){throw 'Chuyen FP16 that bai'}
Write-Host 'ONNX FP16 san sang. Chon STTN_AUTO ONNX VideoWipe FP16 trong app (can CUDA).'
