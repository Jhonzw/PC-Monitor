# ============================================================
#  Setup do PC Monitor
#  Instala as dependencias Python, baixa as DLLs do
#  LibreHardwareMonitor e instala o driver PawnIO.
#  Rode no PowerShell:  .\setup.ps1
# ============================================================
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "[1/3] Pacotes Python (psutil, pythonnet, nvidia-ml-py)..." -ForegroundColor Cyan
python -m pip install --user --upgrade psutil pythonnet nvidia-ml-py

Write-Host "[2/3] DLLs do LibreHardwareMonitor..." -ForegroundColor Cyan
$lib = Join-Path $root "lib"
New-Item -ItemType Directory -Force $lib | Out-Null
$rel = Invoke-RestMethod "https://api.github.com/repos/LibreHardwareMonitor/LibreHardwareMonitor/releases/latest" -Headers @{ "User-Agent" = "pcmonitor-setup" }
$asset = $rel.assets | Where-Object { $_.name -eq "LibreHardwareMonitor.zip" } | Select-Object -First 1
$zip = Join-Path $env:TEMP "lhm.zip"
Invoke-WebRequest $asset.browser_download_url -OutFile $zip
$ex = Join-Path $env:TEMP "lhm_setup_extract"
if (Test-Path $ex) { Remove-Item -Recurse -Force $ex }
Expand-Archive $zip $ex -Force
Copy-Item "$ex\*.dll" $lib -Force
Write-Host "      $((Get-ChildItem $lib -Filter *.dll).Count) DLLs copiadas para lib\"

Write-Host "[3/3] Driver PawnIO (necessario p/ temperatura/potencia da CPU)..." -ForegroundColor Cyan
Write-Host "      O Windows vai pedir permissao (UAC)."
winget install --id namazso.PawnIO --source winget --accept-package-agreements --accept-source-agreements

Write-Host ""
Write-Host "Pronto! Inicie o widget pelo 'PC Monitor.vbs'." -ForegroundColor Green
