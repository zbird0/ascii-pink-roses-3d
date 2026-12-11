# Installs the Python dependencies and checks for ffmpeg (Windows / PowerShell).
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
python -m pip install -r requirements.txt
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { Write-Warning "ffmpeg not found — install it to render MP4 files." }
Write-Host "Ready. Try: python src\roses.py --stage 1"
