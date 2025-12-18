@echo off
title US Stock Analysis Dashboard
echo ======================================
echo   US Stock Analysis Dashboard
echo ======================================
echo.
echo Starting server...
echo.

cd /d "%~dp0"

:: Kill any existing instance on port 5001
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5001 ^| findstr LISTENING') do (
    taskkill /F /PID %%a >nul 2>&1
)

:: Wait a moment
timeout /t 1 /nobreak >nul

:: Start browser after 3 seconds
start "" cmd /c "timeout /t 3 /nobreak >nul && start http://localhost:5001"

:: Start Flask server
python backend\flask_app.py
