@echo off
rem Starts the Nep-Axis website on this computer. Double-click to run.
title Nep-Axis website
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"

if not exist "%PY%" (
    echo Creating .venv ...
    python -m venv .venv || goto :error
)

"%PY%" -c "import django, dotenv, whitenoise, PIL, openpyxl" >nul 2>&1
if errorlevel 1 (
    echo Installing packages. This needs internet and can take a minute ...
    "%PY%" -m pip install -r requirements.txt || goto :error
)

if not exist ".env" (
    echo Creating .env from .env.example ...
    copy ".env.example" ".env" >nul || goto :error
)

"%PY%" manage.py migrate || goto :error

echo.
echo Opening http://127.0.0.1:8000 - press Ctrl+C here to stop the website.
echo.
start "" /min cmd /c "timeout /t 4 /nobreak >nul & start http://127.0.0.1:8000"
"%PY%" manage.py runserver 127.0.0.1:8000 || goto :error
exit /b 0

:error
echo.
echo The website did not start, or it stopped with an error. Read the message above.
pause
exit /b 1
