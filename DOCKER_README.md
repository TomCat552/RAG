# LightRAG Docker 部署指南

## 目录结构

```
├── backend/                # 后端代码
│   ├── app/               # FastAPI 应用
│   ├── Dockerfile         # API 服务镜像
│   ├── Dockerfile.worker  # Worker 镜像
│   ├── main.py            # Uvicorn 入口
│   ├── manage.py          # 管理命令
│   ├── worker.py          # Worker 入口
│   └── requirements.txt   # Python 依赖
├── frontend/              # 前端代码
│   ├── src/               # React 源码
│   ├── Dockerfile         # 前端镜像
│   └── nginx.conf         # Nginx 配置
├── docker-compose.yml     # Docker 编排
└── .env.docker            # 环境变量模板
```

## 快速开始

### 1. 配置环境变量

```bash
cp .env.docker .env
```

编辑 `.env` 文件，填入必要配置：

```bash
# 版本号（用于镜像标签）
BACKEND_VERSION=1.0.0
WORKER_VERSION=1.0.0
FRONTEND_VERSION=1.0.0

# 必填配置
EMBEDDING_API_KEY=your-embedding-api-key
RERANKER_API_KEY=your-reranker-api-key
MINERU_API_KEY=your-mineru-api-key
GRAPH_API_KEY=your-graph-api-key
GRAPH_MODEL=qwen-plus

# 管理员账号
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your-secure-password

# JWT 密钥
JWT_SECRET=change-me-with-a-long-random-string
```

### 2. 构建并启动服务

```bash
# 构建所有镜像
docker compose build

# 启动所有服务
docker compose up -d

# 查看服务状态
docker compose ps
```

### 3. 访问服务

- **前端界面**: http://localhost
- **后端 API**: http://localhost:8001
- **API 文档**: http://localhost:8001/docs
- **图床管理**: http://localhost:8000
- **Neo4j 控制台**: http://localhost:7474

## 版本管理

版本号从 `.env` 文件中读取：

```env
BACKEND_VERSION=1.0.0
WORKER_VERSION=1.0.0
FRONTEND_VERSION=1.0.0
```

构建时会自动添加版本标签：

```bash
# 构建指定版本
docker compose build

# 推送到镜像仓库
docker push lightrag/backend:1.0.0
docker push lightrag/worker:1.0.0
docker push lightrag/frontend:1.0.0
```

## 配置管理

### 初始化流程

系统启动时自动执行：

1. 初始化数据库表结构
2. 从环境变量同步配置到数据库
3. 创建/更新超级管理员账号

### 配置优先级

```
数据库配置 > 环境变量 > 默认值
```

### 手动配置

登录后可在"系统管理"页面修改所有配置，包括：
- **基础配置**：Embedding、Reranker、MinerU 等 API 配置
- **知识图谱**：GRAPH_* 系列配置（LLM API、实体类型、关系类型等）
- **图床**：LSKY_API_URL 和 LSKY_API_TOKEN

## 常用命令

```bash
# 查看日志
docker compose logs -f

# 查看特定服务日志
docker compose logs -f backend
docker compose logs -f worker

# 重启服务
docker compose restart

# 停止服务
docker compose down

# 停止并删除数据
docker compose down -v

# 进入容器
docker exec -it lightrag-backend bash
docker exec -it lightrag-worker bash
```

## 数据持久化

Docker 卷：

- `postgres_data` - PostgreSQL 数据
- `redis_data` - Redis 数据
- `neo4j_data` - Neo4j 数据
- `neo4j_logs` - Neo4j 日志
- `lsky_data` - 图床数据
- `storage_data` - 上传的文档

## 生产环境建议

1. **修改默认密码**: 修改 ADMIN_PASSWORD 和 JWT_SECRET
2. **配置 HTTPS**: 使用 Nginx 或 Traefik 反向代理
3. **限制 CORS**: 配置具体的前端域名
4. **备份数据**: 定期备份 Docker 卷
5. **监控日志**: 配置日志收集

## 故障排查

```bash
# 查看服务状态
docker compose ps

# 查看详细日志
docker compose logs

# 检查数据库
docker exec -it lightrag-postgres psql -U lightrag -c "SELECT * FROM public.system_configs;"

# 检查管理员
docker exec -it lightrag-postgres psql -U lightrag -c "SELECT username, role FROM public.users;"
```
