@echo off
rem Sobe o jogo no Windows sem precisar de make.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -m venv .venv || exit /b 1
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt || exit /b 1
echo.
echo Abra http://localhost:8000 no navegador. Para encerrar, aperte Ctrl+C.
echo.
.venv\Scripts\python -m uvicorn npuzzle.web:app --port 8000
