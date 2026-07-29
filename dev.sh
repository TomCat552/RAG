#!/bin/bash

echo "========================================"
echo "LightRAG 本地开发启动器"
echo "========================================"
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "[错误] Python 3 未安装！"
    exit 1
fi

# 检查 Node
if ! command -v node &> /dev/null; then
    echo "[错误] Node.js 未安装！"
    exit 1
fi

show_menu() {
    echo "请选择操作："
    echo ""
    echo "  1. 仅启动后端"
    echo "  2. 仅启动前端"
    echo "  3. 启动前后端（新终端）"
    echo "  4. 初始化数据库"
    echo "  5. 安装依赖"
    echo "  6. 退出"
    echo ""
    read -p "请输入选项 (1-6): " choice
}

start_backend() {
    echo ""
    echo "正在启动后端..."
    cd "$SCRIPT_DIR/backend"
    
    echo "正在启动 API 服务..."
    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal --title="LightRAG API" -- bash -c "cd '$SCRIPT_DIR/backend' && uvicorn main:app --reload --host 0.0.0.0 --port 8001; exec bash"
    elif command -v xterm &> /dev/null; then
        xterm -title "LightRAG API" -e "cd '$SCRIPT_DIR/backend' && uvicorn main:app --reload --host 0.0.0.0 --port 8001" &
    else
        echo "在当前终端运行（Ctrl+C 停止）"
        uvicorn main:app --reload --host 0.0.0.0 --port 8001
    fi
    
    echo ""
    echo "========================================"
    echo "后端已启动！"
    echo "========================================"
    echo "  - API 地址: http://localhost:8001"
    echo "  - API 文档: http://localhost:8001/docs"
}

start_frontend() {
    echo ""
    echo "正在启动前端..."
    cd "$SCRIPT_DIR/frontend"
    
    if [ ! -d "node_modules" ]; then
        echo "正在安装依赖..."
        npm install
    fi
    
    npm run dev
}

start_both() {
    echo ""
    echo "正在启动后端..."
    cd "$SCRIPT_DIR/backend"
    
    # 后台启动 API
    uvicorn main:app --reload --host 0.0.0.0 --port 8001 &
    API_PID=$!
    
    # 后台启动 Worker
    python3 worker.py &
    WORKER_PID=$!
    
    echo "正在启动前端..."
    cd "$SCRIPT_DIR/frontend"
    
    if [ ! -d "node_modules" ]; then
        echo "正在安装依赖..."
        npm install
    fi
    
    npm run dev &
    FRONTEND_PID=$!
    
    echo ""
    echo "========================================"
    echo "所有服务已启动！"
    echo "========================================"
    echo "  - 前端界面: http://localhost:5173"
    echo "  - 后端 API: http://localhost:8001"
    echo "  - API 文档: http://localhost:8001/docs"
    echo ""
    echo "按 Ctrl+C 停止所有服务"
    
    # 等待 Ctrl+C
    trap "kill $API_PID $WORKER_PID $FRONTEND_PID 2>/dev/null; exit" INT
    wait
}

init_db() {
    echo ""
    echo "正在初始化数据库..."
    cd "$SCRIPT_DIR/backend"
    
    echo ""
    echo "正在执行数据库初始化..."
    python3 manage.py init-db
    
    echo ""
    echo "========================================"
    echo "数据库初始化完成！"
    echo "========================================"
}

install_deps() {
    echo ""
    echo "正在安装后端依赖..."
    cd "$SCRIPT_DIR/backend"
    pip install -r requirements.txt
    
    echo ""
    echo "正在安装前端依赖..."
    cd "$SCRIPT_DIR/frontend"
    npm install
    
    cd "$SCRIPT_DIR"
    
    echo ""
    echo "========================================"
    echo "依赖安装完成！"
    echo "========================================"
}

while true; do
    show_menu
    case $choice in
        1) start_backend; break ;;
        2) start_frontend; break ;;
        3) start_both; break ;;
        4) init_db; break ;;
        5) install_deps; break ;;
        6) exit 0 ;;
        *) echo "无效选项！"; echo "" ;;
    esac
done
