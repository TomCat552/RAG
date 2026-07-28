# LightRAG 项目结构

## 目录树

```
lightrag/
├── backend/                    # 后端服务
│   ├── app/                   # FastAPI 应用代码
│   │   ├── api/              # API 路由
│   │   ├── core/             # 核心配置
│   │   ├── db/               # 数据库连接
│   │   ├── schemas/          # 数据模型
│   │   ├── services/         # 业务服务
│   │   ├── bootstrap.py      # 启动初始化
│   │   └── main.py           # FastAPI 应用
│   ├── storage/              # 文件存储目录
│   ├── Dockerfile            # API 服务镜像
│   ├── Dockerfile.worker     # Worker 镜像
│   ├── main.py               # Uvicorn 入口
│   ├── manage.py             # 管理命令
│   ├── worker.py             # Worker 入口
│   └── requirements.txt      # Python 依赖
│
├── frontend/                   # 前端服务
│   ├── src/                   # React 源码
│   │   ├── components/       # UI 组件
│   │   ├── pages/            # 页面组件
│   │   ├── api.ts            # API 客户端
│   │   └── types.ts          # 类型定义
│   ├── Dockerfile            # 前端镜像
│   ├── nginx.conf            # Nginx 配置
│   └── package.json          # Node 依赖
│
├── docker-compose.yml          # Docker 编排
├── .env.docker                # 环境变量模板
├── start.bat                  # Windows 启动脚本
└── start.sh                   # Linux/Mac 启动脚本
```

## 服务说明

| 服务 | 镜像名 | 端口 | 说明 |
|------|--------|------|------|
| postgres | - | 5432 | PostgreSQL 数据库 |
| redis | - | 6379 | Redis 缓存 |
| neo4j | - | 7687 | Neo4j 图数据库 |
| lsky-pro | - | 8000 | 图床服务 |
| backend | lightrag/backend | 8001 | FastAPI API 服务 |
| worker | lightrag/worker | - | 文档处理工作进程 |
| frontend | lightrag/frontend | 80 | React 前端界面 |

## 版本管理

版本号从 `.env` 文件读取：

```env
BACKEND_VERSION=1.0.0
WORKER_VERSION=1.0.0
FRONTEND_VERSION=1.0.0
```

## 开发模式

### 后端开发

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows
pip install -r requirements.txt
python manage.py init-db
uvicorn main:app --reload
```

### 前端开发

```bash
cd frontend
npm install
npm run dev
```

## Docker 部署

```bash
# 配置环境变量
cp .env.docker .env

# 构建并启动
docker compose build
docker compose up -d
```
