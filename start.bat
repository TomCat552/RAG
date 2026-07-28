@echo off
setlocal

echo ========================================
echo LightRAG Docker 部署脚本
echo ========================================
echo.

REM 检查 .env 文件
if not exist .env (
    echo [警告] 未找到 .env 文件！
    echo.
    echo 请从 .env.docker 模板创建 .env 文件：
    echo   copy .env.docker .env
    echo.
    echo 然后编辑 .env 文件填入 API 密钥。
    echo.
    pause
    exit /b 1
)

REM 检查 Docker
docker --version >nul 2>&1
if errorlevel 1 (
    echo [错误] Docker 未安装或未添加到 PATH！
    echo 请安装 Docker Desktop。
    pause
    exit /b 1
)

REM 检查 Docker Compose
docker compose version >nul 2>&1
if errorlevel 1 (
    docker-compose --version >nul 2>&1
    if errorlevel 1 (
        echo [错误] Docker Compose 未安装！
        echo 请安装 Docker Compose 或使用较新版本的 Docker Desktop。
        pause
        exit /b 1
    )
    set COMPOSE_CMD=docker-compose
) else (
    set COMPOSE_CMD=docker compose
)

echo 请选择操作：
echo.
echo   1. 启动所有服务
echo   2. 停止所有服务
echo   3. 重启所有服务
echo   4. 查看日志
echo   5. 重新构建并启动
echo   6. 初始化数据库
echo   7. 退出
echo.
set /p choice="请输入选项 (1-7): "

if "%choice%"=="1" goto start
if "%choice%"=="2" goto stop
if "%choice%"=="3" goto restart
if "%choice%"=="4" goto logs
if "%choice%"=="5" goto build
if "%choice%"=="6" goto init_db
if "%choice%"=="7" goto end

echo 无效选项！
pause
goto end

:start
echo.
echo 正在启动所有服务...
%COMPOSE_CMD% up -d
echo.
echo 服务已启动！访问地址：
echo   - 前端界面: http://localhost
echo   - 后端 API: http://localhost:8001
echo   - 图床管理: http://localhost:8000
echo.
pause
goto end

:stop
echo.
echo 正在停止所有服务...
%COMPOSE_CMD% down
echo.
echo 服务已停止！
pause
goto end

:restart
echo.
echo 正在重启所有服务...
%COMPOSE_CMD% restart
echo.
echo 服务已重启！
pause
goto end

:logs
echo.
echo 正在显示日志（按 Ctrl+C 退出）...
%COMPOSE_CMD% logs -f
goto end

:build
echo.
echo 正在重新构建并启动服务...
%COMPOSE_CMD% build --no-cache
%COMPOSE_CMD% up -d
echo.
echo 服务构建并启动完成！
pause
goto end

:init_db
echo.
echo 正在初始化数据库...
docker exec -it lightrag-backend python manage.py init-db
echo.
echo 数据库初始化完成！
pause
goto end

:end
endlocal
