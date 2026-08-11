@echo off
title GujiHuohua Startup
echo ================================
echo  GujiHuohua System Startup
echo ================================
echo.

echo [1/2] Starting Backend (Flask port 5010)...
start "Backend-Flask-5010" cmd /k "cd /d %~dp0gujihuouha-main-unified-flask && python app.py"
echo Backend started.

echo [2/2] Starting Frontend (Vue port 8080)...
start "Frontend-Vue-8080" cmd /k "cd /d %~dp0gujihuouha-main-main\gujihuohua_vue && npm run serve"
echo Frontend started.

echo.
echo ================================
echo  Startup Complete!
echo  Backend:  http://localhost:5010
echo  Frontend: http://localhost:8080
echo ================================
echo.
echo Waiting 15s for services to ready, then opening browser...
timeout /t 15 /nobreak >nul
start http://localhost:8080
pause
