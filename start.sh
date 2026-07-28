#!/bin/bash

echo "========================================"
echo "LightRAG Docker 部署脚本"
echo "========================================"
echo ""

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "[警告] 未找到 .env 文件！"
    echo ""
    echo "请从 .env.docker 模板创建 .env 文件："
    echo "  cp .env.docker .env"
    echo ""
    echo "然后编辑 .env 文件填入 API 密钥。"
    exit 1
fi

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "[错误] Docker 未安装！"
    echo "请安装 Docker 和 Docker Compose。"
    exit 1
fi

# 检查 Docker Compose
if docker compose version &> /dev/null; then
    COMPOSE_CMD="docker compose"
elif command -v docker-compose &> /dev/null; then
    COMPOSE_CMD="docker-compose"
else
    echo "[错误] Docker Compose 未安装！"
    exit 1
fi

show_menu() {
    echo "请选择操作："
    echo ""
    echo "  1. 启动所有服务"
    echo "  2. 停止所有服务"
    echo "  3. 重启所有服务"
    echo "  4. 查看日志"
    echo "  5. 重新构建并启动"
    echo "  6. 初始化数据库"
    echo "  7. 退出"
    echo ""
    read -p "请输入选项 (1-7): " choice
}

start_services() {
    echo ""
    echo "正在启动所有服务..."
    $COMPOSE_CMD up -d
    echo ""
    echo "服务已启动！访问地址："
    echo "  - 前端界面: http://localhost"
    echo "  - 后端 API: http://localhost:8001"
    echo "  - 图床管理: http://localhost:8000"
    echo ""
}

stop_services() {
    echo ""
    echo "正在停止所有服务..."
    $COMPOSE_CMD down
    echo ""
    echo "服务已停止！"
}

restart_services() {
    echo ""
    echo "正在重启所有服务..."
    $COMPOSE_CMD restart
    echo ""
    echo "服务已重启！"
}

view_logs() {
    echo ""
    echo "正在显示日志（按 Ctrl+C 退出）..."
    $COMPOSE_CMD logs -f
}

build_services() {
    echo ""
    echo "正在重新构建并启动服务..."
    $COMPOSE_CMD build --no-cache
    $COMPOSE_CMD up -d
    echo ""
    echo "服务构建并启动完成！"
}

init_database() {
    echo ""
    echo "正在初始化数据库..."
    docker exec -it lightrag-backend python manage.py init-db
    echo ""
    echo "数据库初始化完成！"
}

while true; do
    show_menu
    case $choice in
        1) start_services; break ;;
        2) stop_services; break ;;
        3) restart_services; break ;;
        4) view_logs; break ;;
        5) build_services; break ;;
        6) init_database; break ;;
        7) exit 0 ;;
        *) echo "无效选项！"; echo "" ;;
    esac
done
