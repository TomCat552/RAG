# LightRAG 项目结构

## 目录树

```
lightrag/
├── backend/                    # 后端服务
│   ├── app/                   # FastAPI 应用代码
│   │   ├── api/              # API 路由
│   │   │   ├── routes/       # 路由定义
│   │   │   │   ├── auth.py       # 认证接口
│   │   │   │   ├── spaces.py     # 空间/文档管理接口
│   │   │   │   ├── graph.py      # 知识图谱接口
│   │   │   │   ├── system.py     # 系统配置接口
│   │   │   │   └── users.py      # 用户管理接口
│   │   │   ├── deps.py       # 依赖注入
│   │   │   └── space_deps.py # 空间权限依赖
│   │   ├── core/             # 核心配置
│   │   │   └── settings.py   # 应用设置
│   │   ├── db/               # 数据库连接与模型
│   │   │   ├── models.py     # SQLAlchemy 模型
│   │   │   ├── postgres.py   # PostgreSQL 连接
│   │   │   ├── neo4j.py      # Neo4j 连接
│   │   │   └── redis.py      # Redis 连接
│   │   ├── schemas/          # Pydantic 数据模型
│   │   ├── services/         # 业务服务
│   │   │   ├── auth_service.py           # 认证服务
│   │   │   ├── config_service.py         # 配置管理服务
│   │   │   ├── document_service.py       # 文档处理服务（主流程）
│   │   │   ├── embedding_service.py      # 向量化服务
│   │   │   ├── graph_service.py          # 知识图谱服务
│   │   │   ├── graph_extraction_service.py # 图谱抽取与归并
│   │   │   ├── lsky_service.py           # 图床服务（Lsky Pro）
│   │   │   ├── mineru_service.py         # MinerU 文档解析服务
│   │   │   ├── query_service.py          # 查询服务
│   │   │   ├── reranker_service.py       # 重排序服务
│   │   │   ├── space_service.py          # 空间管理服务
│   │   │   └── user_service.py           # 用户管理服务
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
│   │   │   ├── DashboardPage.tsx   # 仪表盘
│   │   │   ├── DocumentsPage.tsx   # 文档管理
│   │   │   ├── GraphPage.tsx       # 知识图谱可视化
│   │   │   ├── LoginPage.tsx       # 登录
│   │   │   ├── MembersPage.tsx     # 成员管理
│   │   │   ├── QueryPage.tsx       # 知识查询
│   │   │   ├── SettingsPage.tsx    # 空间设置
│   │   │   ├── SystemPage.tsx      # 系统管理
│   │   │   └── UsersPage.tsx       # 用户管理
│   │   ├── api.ts            # API 客户端
│   │   └── types.ts          # 类型定义
│   ├── Dockerfile            # 前端镜像
│   ├── nginx.conf            # Nginx 配置
│   └── package.json          # Node 依赖
│
├── docker-compose.yml          # Docker 编排
├── .env.docker                # 环境变量模板
├── dev.bat                    # Windows 本地启动脚本
├── dev.sh                     # Linux/Mac 本地启动脚本
├── start.bat                  # Windows Docker 启动脚本
└── start.sh                   # Linux/Mac Docker 启动脚本
```

## 服务说明

| 服务 | 镜像名 | 端口 | 说明 |
|------|--------|------|------|
| postgres | - | 5432 | PostgreSQL 数据库（带 pgvector 向量扩展） |
| redis | - | 6379 | Redis 缓存（任务队列） |
| neo4j | - | 7687 | Neo4j 图数据库（知识图谱存储） |
| lsky-pro | - | 8089 | Lsky Pro 图床服务 |
| backend | lightrag/backend | 8001 | FastAPI API 服务 |
| worker | lightrag/worker | - | 文档处理工作进程（解析、向量化、图谱抽取） |
| frontend | lightrag/frontend | 80 | React 前端界面 |

## 核心服务说明

### document_service（文档处理服务）
文档处理主流程，协调各子服务完成完整的处理链：
```
解析（MinerU） → 图片上传图床 → 文本切分 → 向量化 → 入库 → 知识图谱抽取
```

### graph_service（知识图谱服务）
- 管理 Neo4j 中的实体和关系数据
- 提供图谱查询、实体详情、图谱同步等功能
- 支持 AI 驱动的实体归并（合并语义等价的实体）

### graph_extraction_service（图谱抽取服务）
- 从文档 chunk 中抽取实体和关系（LLM）
- 构建图谱抽取 prompt
- AI 驱动的实体归并（规范化）

### lsky_service（图床服务）
- 上传图片到 Lsky Pro 图床
- 从 Markdown 中提取图片引用（支持 `![]()` 和 `<img>` 格式）
- 替换文档中的本地图片路径为图床 URL

### mineru_service（MinerU 文档解析服务）
- 调用 MinerU API 解析 PDF、Office、图片等格式
- 输出 Markdown 文本 + 图片文件
- 支持的格式：`.pdf`, `.doc(x)`, `.ppt(x)`, `.xls(x)`, `.png`, `.jpg`, `.jpeg`, `.jp2`, `.webp`, `.gif`, `.bmp`

### embedding_service（向量化服务）
- 调用 DashScope Embedding API 生成文本向量
- 支持批量向量化

### reranker_service（重排序服务）
- 查询时对向量检索结果进行重排序
- 提高检索精度

### query_service（查询服务）
- 向量检索 + 重排序的知识库问答
- 返回相关 chunk 及其来源文档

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
