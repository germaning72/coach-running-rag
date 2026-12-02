@echo off
rem Crea el entorno virtual e instala las dependencias (se corre una sola vez).
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
    echo Creando entorno virtual...
    py -3.12 -m venv .venv 2>nul || python -m venv .venv
)

echo Instalando dependencias...
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt

if not exist .env (
    copy .env.example .env >nul
    echo.
    echo Se creo el archivo .env: abrelo y completa OPENROUTER_API_KEY y TELEGRAM_BOT_TOKEN.
)

echo.
echo Instalacion terminada. Ahora ejecuta iniciar.bat
pause
