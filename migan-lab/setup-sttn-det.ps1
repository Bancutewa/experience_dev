param([ValidateSet('GPU','CPU')][string]$Device='GPU')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$venvPython=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if(-not(Test-Path $venvPython)){throw 'Chay setup.cmd truoc.'}
$torchIndex=if($Device -eq 'GPU'){'https://download.pytorch.org/whl/cu126'}else{'https://download.pytorch.org/whl/cpu'}
& $venvPython -m pip install 'torch==2.14.1' --index-url $torchIndex
if($LASTEXITCODE -ne 0){throw 'Cai PyTorch that bai'}
# ORT GPU provides the onnxruntime module; headless OpenCV provides cv2.
# Do not install their CPU/GUI distributions over the already working runtime.
& $venvPython -m pip install 'rapidocr-onnxruntime==1.4.4' --no-deps
if($LASTEXITCODE -ne 0){throw 'Cai RapidOCR that bai'}
& $venvPython -m pip install 'pyclipper>=1.3' 'shapely>=2,<3' 'PyYAML>=6' 'Pillow>=10' 'six>=1.16' 'gdown>=5,<6'
if($LASTEXITCODE -ne 0){throw 'Cai dependencies OCR that bai'}
if(-not(Test-Path 'models\sttn-masked\sttn.pth')){
    & $venvPython -m backend.download_masked
    if($LASTEXITCODE -ne 0){throw 'Tai trong so STTN that bai; xem README'}
}
Write-Host 'STTN_DET da san sang. Khoi dong lai run.cmd.'
