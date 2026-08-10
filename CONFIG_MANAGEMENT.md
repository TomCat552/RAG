# 配置管理统一方案

## 概述

所有配置统一从数据库 `system_configs` 表读取，环境变量仅用于初始化。

## 配置来源优先级

```
数据库配置 (system_configs) > 环境变量 (.env) > 默认值
```

## 初始化流程

系统启动时（`bootstrap_application()`）：

1. **初始化数据库表结构**
2. **同步环境变量到数据库**
   - 已存在的配置 → 更新值
   - 环境变量缺失 → 跳过（由 superadmin 手动配置）
3. **确保超级管理员存在**
   - 不存在 → 从环境变量创建
   - 已存在 → 确保角色为 SUPER_ADMIN

## 配置分类

### 核心配置（从环境变量初始化）

| 配置键 | 说明 | 环境变量 |
|--------|------|---------|
| EMBEDDING_API_URL | Embedding API 地址 | EMBEDDING_API_URL |
| EMBEDDING_API_KEY | Embedding API 密钥 | EMBEDDING_API_KEY |
| EMBEDDING_MODEL | Embedding 模型 | EMBEDDING_MODEL |
| EMBEDDING_DIMENSION | 向量维度 | EMBEDDING_DIMENSION |
| RERANKER_API_URL | Reranker API 地址 | RERANKER_API_URL |
| RERANKER_API_KEY | Reranker API 密钥 | RERANKER_API_KEY |
| RERANKER_MODEL | Reranker 模型 | RERANKER_MODEL |
| RERANKER_TOP_N | 返回数量 | RERANKER_TOP_N |
| RERANKER_TIMEOUT_SECONDS | 超时时间 | RERANKER_TIMEOUT_SECONDS |
| MINERU_API_URL | MinerU API 地址 | MINERU_API_URL |
| MINERU_API_KEY | MinerU API 密钥 | MINERU_API_KEY |
| MINERU_MODEL_VERSION | 模型版本 | MINERU_MODEL_VERSION |
| MINERU_LANGUAGE | 文档语言 | MINERU_LANGUAGE |

### 知识图谱配置（从环境变量初始化）

| 配置键 | 说明 | 环境变量 |
|--------|------|---------|
| GRAPH_API_URL | 图谱抽取 LLM API 地址 | GRAPH_API_URL |
| GRAPH_API_KEY | 图谱抽取 LLM API 密钥 | GRAPH_API_KEY |
| GRAPH_MODEL | 图谱抽取 LLM 模型 | GRAPH_MODEL |
| GRAPH_TIMEOUT_SECONDS | 请求超时时间（秒） | GRAPH_TIMEOUT_SECONDS |
| GRAPH_MAX_ENTITIES_PER_CHUNK | 每个 chunk 最大实体数 | GRAPH_MAX_ENTITIES_PER_CHUNK |
| GRAPH_ENTITY_TYPES | 实体类型列表（逗号分隔） | GRAPH_ENTITY_TYPES |
| GRAPH_RELATION_TYPES | 关系类型列表（逗号分隔） | GRAPH_RELATION_TYPES |
| GRAPH_CONCURRENCY | 并发抽取数 | GRAPH_CONCURRENCY |

默认实体类型：`Requirement,Module,Feature,TestScenario,Actor,Constraint,BusinessRule,Risk,Priority,DataEntity,Interface,Process`

默认关系类型：`BELONGS_TO,DEPENDS_ON,DERIVES_FROM,EXTENDS,IMPLEMENTS,TESTS,COVERS,RELATES_TO,TRIGGERS,FLOWS_TO,CONTRADICTS,HAS_PRIORITY`

### 图床配置（手动配置）

| 配置键 | 说明 |
|--------|------|
| LSKY_API_URL | Lsky Pro 图床 API 地址 |
| LSKY_API_TOKEN | Lsky Pro 图床 Token |

## 代码修改

### 1. settings.py

新增管理员配置：
```python
admin_username: str = Field(default="", alias="ADMIN_USERNAME")
admin_password: str = Field(default="", alias="ADMIN_PASSWORD")
```

### 2. config_service.py

新增函数：
- `get_config_or_raise()`: 获取配置，不存在则抛出异常
- `init_system_configs()`: 从环境变量初始化配置到数据库
- `ensure_superadmin()`: 确保超级管理员存在

### 3. 服务层修改

- `embedding_service.py`: 从数据库读取 EMBEDDING_* 配置
- `reranker_service.py`: 从数据库读取 RERANKER_* 配置
- `mineru_service.py`: 从数据库读取 MINERU_* 配置
- `graph_extraction_service.py`: 从数据库读取 GRAPH_* 配置
- `lsky_service.py`: 从数据库读取 LSKY_* 配置

### 4. bootstrap.py

启动流程：
```python
def bootstrap_application() -> None:
    initialize_database()
    ensure_neo4j_constraints()
    ping_redis()
    init_system_configs()  # 新增
    ensure_superadmin()    # 新增
```

## 环境变量配置示例

```bash
# .env
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
EMBEDDING_API_KEY=sk-xxx
RERANKER_API_KEY=sk-xxx
MINERU_API_KEY=xxx
JWT_SECRET=your-secret-key

# 知识图谱（可与 Embedding 共用同一 LLM API）
GRAPH_API_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
GRAPH_API_KEY=sk-xxx
GRAPH_MODEL=qwen-plus
```

## 数据库配置查看

```sql
-- 查看所有配置
SELECT config_key, config_value, description, updated_at 
FROM public.system_configs 
ORDER BY config_key;

-- 查看管理员用户
SELECT username, role, status 
FROM public.users 
WHERE role = 'SUPER_ADMIN';
```

## 注意事项

1. **环境变量为空时**：不会写入数据库，需要 superadmin 手动配置
2. **配置已存在时**：会更新为环境变量的值
3. **LSKY 配置**：不会从环境变量初始化，需要手动配置
4. **密码安全**：生产环境务必修改 ADMIN_PASSWORD 和 JWT_SECRET
