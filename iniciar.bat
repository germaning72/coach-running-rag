@echo off
rem Inicia la API y el bot de Telegram, cada uno en su propia ventana.
rem Para detenerlos, cierra las ventanas (o pulsa Ctrl+C en cada una).
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
    echo Falta el entorno virtual. Ejecuta primero instalar.bat
    pause
    exit /b 1
)

start "Coach - API" cmd /k .venv\Scripts\python.exe -m uvicorn app.api:app --port 8000

echo Esperando a que la API este lista...
:esperar
timeout /t 2 /nobreak >nul
curl -s http://localhost:8000/health >nul 2>&1 || goto esperar

start "Coach - Bot Telegram" cmd /k .venv\Scripts\python.exe -m app.telegram_bot

echo.
echo API:            http://localhost:8000/docs
echo Bot Telegram:   abre tu bot y escribe /start
