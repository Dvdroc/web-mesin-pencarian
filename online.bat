@echo off
REM Klik dua kali file ini untuk menyalakan website + Cloudflare Tunnel (online).
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "%~dp0online.ps1"
echo.
echo Tunnel/web sudah berhenti. Tekan tombol apa saja untuk menutup.
pause >nul
