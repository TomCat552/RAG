# LightRAG 快速启动指南

## Docker 部署（推荐）

```bash
# 1. 配置
cp .env.docker .env
# 编辑 .env，填入 EMBEDDING_API_KEY、RERANKER_API_KEY、MINERU_API_KEY

# 2. 启动
docker compose up -d

# 3. 访问
# 前端: http://localhost
# API: http://localhost:8001/docs
```

## 本地开发

### Windows

```bash
dev.bat
```

### Linux/Mac

```bash
chmod +x dev.sh
./dev.sh
```

### 手动启动

```bash
# 1. 启动数据库
docker compose up -d postgres redis neo4j

# 2. 后端
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 创建 backend/.env 文件（参考 LOCAL_DEPLOYMENT.md）

python manage.py init-db
uvicorn main:app --reload --port 8001 &

# 新终端
cd backend
python worker.py

# 3. 前端（新终端）
cd frontend
npm install
npm run dev
```

### 访问地址

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost:5173 |
| API | http://localhost:8001 |
| 文档 | http://localhost:8001/docs |

## 首次使用

1. 访问前端地址
2. 注册管理员账号（或使用 ADMIN_USERNAME/ADMIN_PASSWORD 登录）
3. 创建空间
4. 上传文档
5. 开始查询

## 环境变量说明

| 变量 | 说明 | 必填 |
|------|------|------|
| EMBEDDING_API_KEY | DashScope Embedding 密钥 | 是 |
| RERANKER_API_KEY | DashScope Reranker 密钥 | 是 |
| MINERU_API_KEY | MinerU 文档解析密钥 | 是 |
| GRAPH_API_KEY | 知识图谱 LLM 密钥 | 是 |
| GRAPH_MODEL | 知识图谱 LLM 模型（如 qwen-plus） | 是 |
| ADMIN_USERNAME | 管理员用户名 | 否（默认 admin） |
| ADMIN_PASSWORD | 管理员密码 | 是 |
| JWT_SECRET | JWT 认证密钥 | 是 |

## 常见问题

**Q: 数据库连接失败？**
A: 确保 PostgreSQL 运行：`docker compose ps postgres`

**Q: 配置未生效？**
A: 系统启动时会从环境变量同步配置到数据库，之后所有配置从数据库读取

**Q: Worker 不处理文档？**
A: 检查 Worker 日志，确保 API 密钥配置正确
