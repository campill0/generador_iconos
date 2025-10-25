@echo off
setlocal

for %%I in ("%~dp0.") do set "APP_ROOT=%%~fI"
cd /d "%APP_ROOT%"

start "FastAPI Server" cmd /k pushd "%APP_ROOT%" ^&^& uvicorn main:app --reload --app-dir "%APP_ROOT%" --reload-dir "%APP_ROOT%"
start "" "%APP_ROOT%\index.html"
echo Servidor iniciado en http://localhost:8000 y la interfaz se abrio en el navegador.
