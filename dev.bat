@echo off
chcp 65001 >nul
setlocal

echo ========================================
echo LightRAG Local Dev Launcher
echo ========================================
echo.

echo 1. Start Backend
echo 2. Start Frontend
echo 3. Start Both
echo 4. Init Database
echo 5. Install Deps
echo 6. Exit
echo.
set /p choice=Select (1-6): 

if "%choice%"=="1" goto start_backend
if "%choice%"=="2" goto start_frontend
if "%choice%"=="3" goto start_both
if "%choice%"=="4" goto init_db
if "%choice%"=="5" goto install_deps
if "%choice%"=="6" goto end

echo Invalid choice!
pause
goto end

:start_backend
echo.
echo Starting backend...
cd /d "%~dp0backend"
start "API" cmd /k "uvicorn main:app --reload --host 0.0.0.0 --port 8001"
start "Worker" cmd /k "python worker.py"
echo Backend started! API: http://localhost:8001
pause
goto end

:start_frontend
echo.
echo Starting frontend...
cd /d "%~dp0frontend"
if not exist node_modules npm install
npm run dev
goto end

:start_both
echo.
echo Starting backend...
cd /d "%~dp0backend"
start "API" cmd /k "uvicorn main:app --reload --host 0.0.0.0 --port 8001"
start "Worker" cmd /k "python worker.py"
echo Starting frontend...
cd /d "%~dp0frontend"
if not exist node_modules npm install
start "Frontend" cmd /k "npm run dev"
echo All started! Frontend: http://localhost:5173 API: http://localhost:8001
pause
goto end

:init_db
echo.
echo Init database...
cd /d "%~dp0backend"
python manage.py init-db
echo Done!
pause
goto end

:install_deps
echo.
echo Install backend deps...
cd /d "%~dp0backend"
pip install -r requirements.txt
echo.
echo Install frontend deps...
cd /d "%~dp0frontend"
npm install
echo Done!
pause
goto end

:end
endlocal
