# LightRAG Service

多租户知识库管理系统，支持文档上传、向量化、智能检索、知识图谱和管理。

## 功能特性

- 📄 **文档管理**：支持多种格式文档上传和解析（PDF、Word、PPT、Excel、图片、Markdown）
- 🔍 **智能查询**：基于向量检索和重排序的知识库问答
- 🕸️ **知识图谱**：自动从文档中抽取实体和关系，构建可视化知识图谱，支持 AI 驱动的实体归并
- 🖼️ **图床集成**：文档解析后的图片自动上传到 Lsky Pro 图床，替换为可访问的 URL
- 👥 **多租户**：空间隔离，支持私有和共享空间
- 🔐 **权限管理**：管理员、成员、只读三种角色
- 📊 **系统管理**：配置参数管理，图床集成

## 技术架构

- **后端**：FastAPI + PostgreSQL + Redis + Neo4j
- **前端**：React + TypeScript + Tailwind CSS
- **向量检索**：pgvector + DashScope Embedding
- **重排序**：qwen3-rerank
- **文档解析**：MinerU
- **知识图谱**：Neo4j + LLM 实体/关系抽取
- **图床**：Lsky Pro

## 快速开始

### 方式一：Docker 部署（推荐）

```bash
# 1. 配置环境变量
cp .env.docker .env
# 编辑 .env 填入 API 密钥

# 2. 启动服务
docker compose up -d

# 3. 访问 http://localhost
```

详见 [Docker 部署指南](DOCKER_README.md)

### 方式二：本地开发部署

#### 前置要求

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+ (带 pgvector)
- Redis 7+
- Neo4j 5+

#### 启动步骤

**Windows：**
```bash
# 使用启动脚本
dev.bat
```

**Linux/Mac：**
```bash
chmod +x dev.sh
./dev.sh
```

**手动启动：**

```bash
# 1. 启动数据库服务（Docker）
docker compose up -d postgres redis neo4j

# 2. 后端部署
cd backend
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows
pip install -r requirements.txt

# 配置环境变量（在 backend 目录创建 .env）
# 参考 LOCAL_DEPLOYMENT.md

# 初始化数据库
python manage.py init-db

# 启动 API
uvicorn main:app --reload --port 8001

# 新终端启动 Worker
cd backend
python worker.py

# 3. 前端部署（新终端）
cd frontend
npm install
npm run dev
```

详见 [本地部署指南](LOCAL_DEPLOYMENT.md)

## 访问地址

| 服务 | 地址 |
|------|------|
| 前端界面 | http://localhost:5173（开发）/ http://localhost（Docker） |
| 后端 API | http://localhost:8001 |
| API 文档 | http://localhost:8001/docs |
| Neo4j 控制台 | http://localhost:7474 |

## 项目结构

```
lightrag/
├── backend/                # 后端服务
│   ├── app/               # FastAPI 应用
│   ├── Dockerfile         # API 镜像
│   ├── Dockerfile.worker  # Worker 镜像
│   └── requirements.txt   # Python 依赖
├── frontend/              # 前端服务
│   ├── src/               # React 源码
│   ├── Dockerfile         # 前端镜像
│   └── nginx.conf         # Nginx 配置
├── docker-compose.yml     # Docker 编排
├── dev.bat                # Windows 本地启动脚本
└── dev.sh                 # Linux/Mac 本地启动脚本
```

详见 [项目结构说明](PROJECT_STRUCTURE.md)

## 配置管理

### 初始化流程

系统启动时自动：
1. 初始化数据库表结构
2. 从环境变量同步配置到数据库
3. 创建管理员账号

### 配置来源

```
数据库配置 > 环境变量 > 默认值
```

所有配置可通过前端"系统管理"页面修改。

详见 [配置管理文档](CONFIG_MANAGEMENT.md)

## 文档处理流程

```
上传文件 → 解析（MinerU） → 图片上传图床 → 文本切分 → 向量化 → 入库
                                     ↓
                              知识图谱抽取（LLM） → 写入 Neo4j
```

1. **解析**：MinerU 将 PDF/Office/图片解析为 Markdown
2. **图床上传**：提取 Markdown 中的图片引用（支持 `![]()` 和 `<img>` 格式），上传到 Lsky Pro 图床，替换为可访问 URL
3. **切分**：按 800 字符切分文本
4. **向量化**：调用 Embedding API 生成向量，写入 PostgreSQL
5. **图谱抽取**：LLM 从每个 chunk 中抽取实体和关系，写入 Neo4j

## API 接口

### 认证
- `POST /api/v1/auth/register` - 用户注册
- `POST /api/v1/auth/login` - 用户登录
- `GET /api/v1/auth/me` - 获取当前用户

### 空间管理
- `POST /api/v1/spaces` - 创建空间
- `GET /api/v1/spaces` - 获取空间列表
- `DELETE /api/v1/spaces/{id}` - 删除空间

### 文档管理
- `POST /api/v1/spaces/{id}/documents` - 上传文档
- `GET /api/v1/spaces/{id}/documents` - 获取文档列表
- `DELETE /api/v1/spaces/{id}/documents/{id}` - 删除文档

### 知识查询
- `POST /api/v1/spaces/{id}/query` - 查询知识库

### 知识图谱
- `GET /api/v1/graph/spaces/{id}` - 获取空间知识图谱
- `GET /api/v1/graph/spaces/{id}/jobs` - 获取图谱抽取任务列表
- `GET /api/v1/graph/spaces/{id}/entities/{entity_id}` - 获取实体详情
- `POST /api/v1/graph/spaces/{id}/normalize` - AI 驱动的实体归并
- `POST /api/v1/graph/spaces/{id}/documents/{doc_id}/resync` - 重新抽取文档图谱
- `POST /api/v1/graph/sync` - 全量同步（管理员）

### 成员管理
- `POST /api/v1/spaces/{id}/members` - 添加成员
- `GET /api/v1/spaces/{id}/members` - 获取成员列表

### 系统管理
- `GET /api/v1/system/configs` - 获取配置列表
- `PUT /api/v1/system/configs/{key}` - 更新配置

## 文档

- [Docker 部署指南](DOCKER_README.md)
- [本地部署指南](LOCAL_DEPLOYMENT.md)
- [项目结构说明](PROJECT_STRUCTURE.md)
- [配置管理文档](CONFIG_MANAGEMENT.md)
- [部署检查清单](DEPLOYMENT_CHECKLIST.md)

## 许可证

MIT License
