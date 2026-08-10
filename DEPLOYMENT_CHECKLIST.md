# LightRAG 部署检查清单

## 部署前准备

### 1. 环境要求
- [ ] Docker 版本 >= 20.10
- [ ] Docker Compose 版本 >= 2.0
- [ ] 至少 4GB 可用内存
- [ ] 至少 10GB 可用磁盘空间

### 2. API 密钥准备
- [ ] DashScope Embedding API 密钥
- [ ] DashScope Reranker API 密钥
- [ ] MinerU 文档解析 API 密钥
- [ ] 知识图谱 LLM API 密钥（可与 Embedding 共用）
- [ ] Lsky Pro 图床 Token（可选，用于图片上传）

### 3. 配置文件
- [ ] 复制 `.env.docker` 为 `.env`
- [ ] 填写所有必需的 API 密钥
- [ ] 修改 `JWT_SECRET` 为随机字符串
- [ ] 确认端口配置不冲突

## 部署步骤

### 1. 启动服务
```bash
# Windows
start.bat

# Linux/Mac
chmod +x start.sh
./start.sh
```

或手动执行：
```bash
docker compose up -d
```

### 2. 检查服务状态
```bash
docker compose ps
```

所有服务应该显示为 `healthy` 或 `running`：
- [ ] lightrag-postgres - healthy
- [ ] lightrag-redis - healthy
- [ ] lightrag-neo4j - healthy
- [ ] lightrag-lsky-pro - running
- [ ] lightrag-backend - healthy
- [ ] lightrag-worker - running
- [ ] lightrag-frontend - running

### 3. 初始化数据库
```bash
docker exec -it lightrag-backend python manage.py init-db
```

### 4. 创建管理员用户
```bash
curl -X POST http://localhost:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "your-secure-password"}'
```

### 5. 验证服务
- [ ] 访问前端: http://localhost
- [ ] 使用管理员账号登录
- [ ] 创建测试空间
- [ ] 上传测试文档
- [ ] 测试查询功能
- [ ] 测试知识图谱功能（"知识图谱"页面）

## 常见问题

### 1. 端口被占用
修改 `.env` 文件中的端口配置：
```env
FRONTEND_PORT=8080
BACKEND_PORT=8002
LSKY_PORT=8001
```

### 2. 数据库连接失败
检查 PostgreSQL 是否健康：
```bash
docker compose logs postgres
docker exec lightrag-postgres pg_isready -U lightrag
```

### 3. 文档处理失败
查看 Worker 日志：
```bash
docker compose logs worker
```

### 4. 前端无法访问 API
检查 nginx 配置和后端状态：
```bash
docker compose logs frontend
docker compose logs backend
```

## 生产环境建议

### 1. 安全配置
- [ ] 使用强密码
- [ ] 配置 HTTPS
- [ ] 限制 CORS 来源
- [ ] 配置防火墙规则

### 2. 数据备份
```bash
# 备份数据库
docker exec lightrag-postgres pg_dump -U lightrag lightrag > backup.sql

# 备份所有数据
docker compose down
tar -czf backup.tar.gz /var/lib/docker/volumes/rag_*
```

### 3. 监控
- [ ] 配置日志收集
- [ ] 设置健康检查告警
- [ ] 监控资源使用

### 4. 性能优化
- [ ] 配置 Redis 持久化
- [ ] 调整 PostgreSQL 参数
- [ ] 配置 nginx 缓存

## 更新版本

```bash
# 拉取最新代码
git pull

# 重新构建
docker compose build

# 重启服务
docker compose up -d
```

## 回滚版本

```bash
# 停止服务
docker compose down

# 恢复备份
tar -xzf backup.tar.gz -C /

# 启动服务
docker compose up -d
```
