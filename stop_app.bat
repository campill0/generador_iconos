@echo off
setlocal

for %%I in ("%~dp0.") do set "APP_ROOT=%%~fI"
set "FRONTEND_HTML=%APP_ROOT%\index.html"

echo Deteniendo procesos de uvicorn...

taskkill /FI "WINDOWTITLE eq FastAPI Server" /T /F >nul 2>&1
taskkill /IM uvicorn.exe /F >nul 2>&1

echo Cerrando ventana del frontend...
powershell -NoProfile -Command ^
    "$path = [System.IO.Path]::GetFullPath('%FRONTEND_HTML%');" ^
    "$uriPath = 'file:///' + ($path -replace '\\\\','/');" ^
    "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and ( $_.CommandLine -like ('*' + $path + '*') -or $_.CommandLine -like ('*' + $uriPath + '*') ) } | ForEach-Object { try { Stop-Process -Id $_.ProcessId -Force -ErrorAction Stop } catch {} }"

echo Procesos detenidos (si existian).
