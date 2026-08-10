# LightRAG 本地部署指南

## 前置要求

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+ (带 pgvector 扩展)
- Redis 7+
- Neo4j 5+

## 一、启动依赖服务（Docker）

使用 Docker 启动数据库服务：

```bash
# 启动 PostgreSQL、Redis、Neo4j
docker compose up -d postgres redis neo4j
```

或者手动安装这些服务。

## 二、后端部署

### 1. 进入后端目录

```bash
cd backend
```

### 2. 创建 Python 虚拟环境

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux/Mac
python3 -m venv .venv
source .venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

在 `backend` 目录创建 `.env` 文件：

```bash
# 数据库配置
PGHOST=127.0.0.1
PGPORT=5432
PGDATABASE=lightrag
PGUSER=lightrag
PGPASSWORD=lightrag123

# JWT 配置
JWT_SECRET=your-secret-key-here

# 管理员账号（首次启动自动创建）
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123

# Redis 配置
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
REDIS_DB=0

# Neo4j 配置
NEO4J_URI=bolt://127.0.0.1:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=lightrag123

# Embedding API（必填）
EMBEDDING_API_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
EMBEDDING_API_KEY=your-api-key
EMBEDDING_MODEL=text-embedding-v4
EMBEDDING_DIMENSION=1024

# Reranker API（必填）
RERANKER_API_URL=https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank
RERANKER_API_KEY=your-api-key
RERANKER_MODEL=qwen3-rerank
RERANKER_TOP_N=10

# MinerU API（必填）
MINERU_API_URL=https://mineru.net/api/v4
MINERU_API_KEY=your-api-key
MINERU_MODEL_VERSION=vlm
MINERU_LANGUAGE=ch

# 知识图谱（必填，可与 Embedding 共用同一 LLM API）
GRAPH_API_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
GRAPH_API_KEY=your-api-key
GRAPH_MODEL=qwen-plus
GRAPH_TIMEOUT_SECONDS=60
GRAPH_MAX_ENTITIES_PER_CHUNK=50
GRAPH_ENTITY_TYPES=Requirement,Module,Feature,TestScenario,Actor,Constraint,BusinessRule,Risk,Priority,DataEntity,Interface,Process
GRAPH_RELATION_TYPES=BELONGS_TO,DEPENDS_ON,DERIVES_FROM,EXTENDS,IMPLEMENTS,TESTS,COVERS,RELATES_TO,TRIGGERS,FLOWS_TO,CONTRADICTS,HAS_PRIORITY
GRAPH_CONCURRENCY=3

# CORS 配置
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

### 5. 初始化数据库

```bash
python manage.py init-db
```

这会：
- 创建数据库表结构
- 从环境变量同步配置到数据库
- 创建管理员账号

### 6. 启动 API 服务

```bash
# 开发模式（热重载）
uvicorn main:app --reload --host 0.0.0.0 --port 8001

# 生产模式
uvicorn main:app --host 0.0.0.0 --port 8001 --workers 4
```

API 文档：http://localhost:8001/docs

### 7. 启动 Worker（新终端）

```bash
cd backend
# 激活虚拟环境
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# 启动 Worker
python worker.py
```

## 三、前端部署

### 1. 进入前端目录

```bash
cd frontend
```

### 2. 安装依赖

```bash
npm install
```

### 3. 配置 API 地址（可选）

默认情况下，前端开发服务器会代理 `/api` 请求到 `http://127.0.0.1:8001`。

如需修改，编辑 `vite.config.ts`：

```typescript
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8001",  // 修改为你的后端地址
        changeOrigin: true,
      },
    },
  },
});
```

### 4. 启动开发服务器

```bash
npm run dev
```

前端地址：http://localhost:5173

### 5. 构建生产版本（可选）

```bash
# 构建
npm run build

# 预览构建结果
npm run preview
```

构建产物在 `dist` 目录，可用 Nginx 托管。

## 四、访问服务

| 服务 | 地址 |
|------|------|
| 前端界面 | http://localhost:5173 |
| 后端 API | http://localhost:8001 |
| API 文档 | http://localhost:8001/docs |
| Neo4j 控制台 | http://localhost:7474 |

## 五、配置说明

### 配置管理

系统启动时会自动：
1. 从环境变量同步配置到数据库
2. 创建管理员账号（如果不存在）

运行时所有配置从数据库读取，可通过前端"系统管理"页面修改。

### 手动配置 Lsky 图床

登录后进入"系统管理"页面，"图床"标签页，添加：
- `LSKY_API_URL` - 图床 API 地址
- `LSKY_API_TOKEN` - 图床 Token

配置图床后，文档解析中的图片会自动上传到图床，替换为可访问的 URL。

## 六、常用命令

```bash
# 后端
cd backend
python manage.py init-db          # 初始化数据库
uvicorn main:app --reload         # 启动 API
python worker.py                  # 启动 Worker

# 前端
cd frontend
npm run dev                       # 启动开发服务器
npm run build                     # 构建生产版本
```

## 七、故障排查

### 数据库连接失败

检查 PostgreSQL 是否运行：
```bash
# Docker 方式
docker compose ps postgres

# 或直接连接测试
psql -h 127.0.0.1 -U lightrag -d lightrag
```

### 配置未生效

检查数据库配置：
```bash
psql -h 127.0.0.1 -U lightrag -d lightrag -c "SELECT * FROM public.system_configs;"
```

### Worker 处理失败

查看 Worker 日志输出，确保：
- API 密钥配置正确
- MinerU 服务可用
- Redis 连接正常
