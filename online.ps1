# Jalankan web lokal + Cloudflare Tunnel (URL publik sementara)
# Pakai: double-click online.bat, atau:
#   powershell -ExecutionPolicy Bypass -File .\online.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root ".venv\Scripts\python.exe"
$cloudflared = Join-Path $root "tools\cloudflared.exe"

if (-not (Test-Path $python)) {
    Write-Host "ERROR: .venv tidak ditemukan di $python" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path $cloudflared)) {
    Write-Host "ERROR: cloudflared tidak ditemukan di $cloudflared" -ForegroundColor Red
    exit 1
}

Write-Host "1) Menjalankan web di http://127.0.0.1:5000 ..." -ForegroundColor Cyan
$web = Start-Process -FilePath $python -ArgumentList "webapp.py" -WorkingDirectory $root -PassThru
try {
    Start-Sleep -Seconds 3

    Write-Host "2) Membuka Cloudflare Tunnel..." -ForegroundColor Cyan
    Write-Host "   Salin URL https://xxxx.trycloudflare.com yang muncul di bawah." -ForegroundColor Yellow
    Write-Host "   Biarkan jendela ini terbuka selama website dipakai." -ForegroundColor Yellow
    Write-Host "   Tekan Ctrl+C untuk berhenti (web ikut berhenti)." -ForegroundColor Yellow
    & $cloudflared tunnel --url http://127.0.0.1:5000
}
finally {
    if ($web -and -not $web.HasExited) {
        Stop-Process -Id $web.Id -Force -ErrorAction SilentlyContinue
        Write-Host "Web dihentikan." -ForegroundColor Cyan
    }
}
