@echo off
setlocal

echo ========================================
echo LightRAG 本地开发启动器
echo ========================================
echo.

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] Python 未安装或未添加到 PATH！
    pause
    exit /b 1
)

REM 检查 Node
node --version >nul 2>&1
if errorlevel 1 (
    echo [错误] Node.js 未安装或未添加到 PATH！
    pause
    exit /b 1
)

echo 请选择操作：
echo.
echo   1. 仅启动后端
echo   2. 仅启动前端
echo   3. 启动前后端（新窗口）
echo   4. 初始化数据库
echo   5. 安装依赖
echo   6. 退出
echo.
set /p choice="请输入选项 (1-6): "

if "%choice%"=="1" goto start_backend
if "%choice%"=="2" goto start_frontend
if "%choice%"=="3" goto start_both
if "%choice%"=="4" goto init_db
if "%choice%"=="5" goto install_deps
if "%choice%"=="6" goto end

echo 无效选项！
pause
goto end

:start_backend
echo.
echo 正在启动后端...
cd backend
if not exist .venv (
    echo 正在创建虚拟环境...
    python -m venv .venv
)
call .venv\Scripts\activate
pip install -r requirements.txt -q
echo 正在启动 API 服务...
start "LightRAG API" cmd /k "uvicorn main:app --reload --host 0.0.0.0 --port 8001"
echo 正在启动 Worker 服务...
start "LightRAG Worker" cmd /k "python worker.py"
echo.
echo 后端已启动！
echo   - API 地址: http://localhost:8001
echo   - API 文档: http://localhost:8001/docs
pause
goto end

:start_frontend
echo.
echo 正在启动前端...
cd frontend
if not exist node_modules (
    echo 正在安装依赖...
    npm install
)
npm run dev
goto end

:start_both
echo.
echo 正在启动后端...
cd backend
if not exist .venv (
    echo 正在创建虚拟环境...
    python -m venv .venv
)
call .venv\Scripts\activate
pip install -r requirements.txt -q
start "LightRAG API" cmd /k "uvicorn main:app --reload --host 0.0.0.0 --port 8001"
start "LightRAG Worker" cmd /k "python worker.py"
cd ..

echo 正在启动前端...
cd frontend
if not exist node_modules (
    echo 正在安装依赖...
    npm install
)
start "LightRAG Frontend" cmd /k "npm run dev"
cd ..

echo.
echo 所有服务已启动！
echo   - 前端界面: http://localhost:5173
echo   - 后端 API: http://localhost:8001
echo   - API 文档: http://localhost:8001/docs
pause
goto end

:init_db
echo.
echo 正在初始化数据库...
cd backend
if not exist .venv (
    echo 正在创建虚拟环境...
    python -m venv .venv
)
call .venv\Scripts\activate
pip install -r requirements.txt -q
python manage.py init-db
cd ..
echo.
pause
goto end

:install_deps
echo.
echo 正在安装后端依赖...
cd backend
if not exist .venv (
    echo 正在创建虚拟环境...
    python -m venv .venv
)
call .venv\Scripts\activate
pip install -r requirements.txt
cd ..

echo.
echo 正在安装前端依赖...
cd frontend
npm install
cd ..

echo.
echo 依赖安装完成！
pause
goto end

:end
endlocal
