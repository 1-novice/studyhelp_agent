@echo off
chcp 65001 >nul
echo ========================================
echo   StudyHelp Agent - Quick Start
echo ========================================
echo.

echo [1/2] Starting Backend API on port 8000...
start "StudyHelp Backend" cmd /k "cd /d %~dp0 && python run_web.py"

timeout /t 2 /nobreak >nul

echo [2/2] Starting Frontend Server on port 3000...
start "StudyHelp Frontend" cmd /k "cd /d %~dp0 && python start_frontend.py"

timeout /t 2 /nobreak >nul

echo.
echo ========================================
echo   ✅ Both servers started!
echo ========================================
echo.
echo 🌐 Backend API:  http://localhost:8000
echo 🌐 Frontend App: http://localhost:3000/index.html
echo.
echo 📖 Open this in your browser: http://localhost:3000/index.html
echo.
echo Press any key to open browser...
pause >nul

start "" http://localhost:3000/index.html
