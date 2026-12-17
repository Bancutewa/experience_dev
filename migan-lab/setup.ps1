param(
    [ValidateSet('GPU','CPU')][string]$Device = 'GPU',
    [string]$Python = 'python'
)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    & $Python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Can Python 3.10+ (khuyen nghi 3.12). Dung -Python <duong dan python.exe>.' }
}
$venvPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Khong cap nhat duoc pip' }
if ($Device -eq 'CPU') {
    & $venvPython -m pip uninstall -y onnxruntime-gpu
    $cpuRequirements = Get-Content requirements.txt | Where-Object { $_ -notmatch '^(onnxruntime-gpu|nvidia-)' }
    $cpuRequirements | Set-Content requirements-cpu.generated.txt
    & $venvPython -m pip install -r requirements-cpu.generated.txt 'onnxruntime==1.23.2'
    if ($LASTEXITCODE -ne 0) { throw 'Cai dependencies CPU that bai' }
    Remove-Item -LiteralPath requirements-cpu.generated.txt
} else {
    & $venvPython -m pip uninstall -y onnxruntime
    & $venvPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Cai dependencies GPU that bai' }
}
& $venvPython -c "from pathlib import Path; from huggingface_hub import hf_hub_download; p=Path('models/migan_pipeline_v2.onnx'); p.parent.mkdir(exist_ok=True); print(str(p) if p.exists() else hf_hub_download('andraniksargsyan/migan','migan_pipeline_v2.onnx',local_dir='models'))"
if ($LASTEXITCODE -ne 0) { throw 'Tai model that bai; kiem tra ket noi Hugging Face' }
& $venvPython -m backend.model_files
if ($LASTEXITCODE -ne 0) { throw 'Tai STTN ONNX that bai; kiem tra ket noi GitHub' }
if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) { throw 'Can Node.js 22.12+ de chay React/Vite frontend.' }
Push-Location frontend
try {
    if (Test-Path package-lock.json) { & npm.cmd ci } else { & npm.cmd install }
    if ($LASTEXITCODE -ne 0) { throw 'Cai frontend dependencies that bai' }
} finally { Pop-Location }
Write-Host 'Setup xong. Chay run.cmd -> FE http://127.0.0.1:5173 / BE http://127.0.0.1:8080'
