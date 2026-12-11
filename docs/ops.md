# 运维手册

## 配置

所有配置外置到 `.env`，镜像里不含任何密钥。改完配置需重启生效。

| 配置项 | 说明 | 生产要求 |
|---|---|---|
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | 数据库连接 | **必须改掉默认密码** |
| `JWT_SECRET` | JWT 签名密钥 | **必须换成随机强密钥** |
| `JWT_EXPIRE_MINUTES` | token 有效期（分钟） | 按需 |
| `AI_API_KEY` | 大模型 key，留空走规则降级 | 按需 |
| `AI_BASE_URL` / `AI_MODEL` | OpenAI 兼容接口 | 按需 |
| `AI_TIMEOUT` | AI 调用超时秒数，超时降级 | 默认 3 |
| `APP_NAME` / `DEBUG` | 应用名 / 调试模式 | 生产 `DEBUG=false` |

生成随机 JWT 密钥：

```powershell
python -c "import secrets;print(secrets.token_urlsafe(32))"
```

## 启动与停止

```powershell
docker compose up -d --build     # 构建 + 启动（首次或改代码后）
docker compose ps                # 看服务状态与健康检查
docker compose logs -f app       # 实时看应用日志
docker compose logs -f db        # 实时看数据库日志
docker compose restart app       # 只重启应用
docker compose down              # 停止，保留数据卷
docker compose down -v           # 停止并清空数据卷（危险：数据全丢）
```

### 国内网络部署注意（实测踩坑）

容器内 apt/npm/pip 走自己的网络栈，**不继承宿主机代理**，国内直连官方源会超时：

1. **拉镜像**：Docker Desktop → Settings → Docker Engine，在 JSON 里加镜像加速（注意整段只有一对大括号，与原有 `builder` 等键合并）：
   ```json
   {
     "builder": { "gc": { "defaultKeepStorage": "20GB", "enabled": true } },
     "registry-mirrors": ["https://docker.1ms.run", "https://docker.xuanyuan.me"]
   }
   ```
   改完点 `Apply & Restart`。镜像站地址会失效，失效时换新的即可。

2. **pip 装依赖**：Dockerfile 已用 `ARG PIP_INDEX_URL` 默认走清华源，无需改动。国外网络可在构建时覆盖：
   ```powershell
   docker compose build --build-arg PIP_INDEX_URL=https://pypi.org/simple
   ```

3. **首次启动前**：确认 `.env` 含 `POSTGRES_PASSWORD`（compose 用 `${VAR:?}` 强制必填，缺失会报 `missing a value`）。项目只有 `.env.example` 模板，复制后填随机密码。

## 数据库迁移

应用容器启动时会自动执行 `alembic upgrade head`，通常不用手动干预。需要手动时：

```powershell
# 进入运行中的容器执行
docker compose exec app alembic current           # 看当前版本
docker compose exec app alembic upgrade head      # 升到最新
docker compose exec app alembic downgrade -1      # 回退一个版本（谨慎）

# 本地开发环境（SQLite）
E:\开发\python.exe -m alembic current
E:\开发\python.exe -m alembic upgrade head
```

**改了模型字段必须生成迁移脚本**，不要只改代码：

```powershell
E:\开发\python.exe -m alembic revision --autogenerate -m "说明"
# 检查生成的 migrations/versions/xxx.py 无误后提交
```

## 备份与恢复

```powershell
# 备份（导出 SQL）
docker compose exec -T db pg_dump -U tickethub tickethub > backup.sql

# 恢复
docker compose exec -T db psql -U tickethub tickethub < backup.sql
```

把 `tickethub` 换成你 `.env` 里的 `POSTGRES_USER` / `POSTGRES_DB`。数据卷 `pgdata` 存在宿主机 Docker 存储里，`docker compose down` 不会删它，只有 `down -v` 会。

## 日志位置

- 应用日志：`docker compose logs app`（标准输出，uvicorn 写 stderr）
- 数据库日志：`docker compose logs db`
- 分类降级会打 WARNING 日志（形如「工单 X 分类写回失败」），说明 AI 调用异常但已自动降级，不影响主流程

## 常见故障

**Q：`docker compose up` 报 `POSTGRES_PASSWORD is required`**
A：没建 `.env` 或没设密码。执行 `Copy-Item .env.example .env` 并填好 `POSTGRES_PASSWORD`、`JWT_SECRET`。

**Q：app 容器反复重启 / `depends_on` 卡住**
A：看 `docker compose logs db` 确认 PostgreSQL 是否健康。app 只在 db 健康检查通过后才启动；db 密码和 `.env` 不一致会起不来。

**Q：接口返回 401，但 token 是刚登录拿的**
A：检查 `JWT_SECRET` 是否变过——变了会导致旧 token 全部失效，重新登录即可。token 默认 60 分钟过期。

**Q：AI 分类一直是 `fallback`（规则兜底）**
A：正常现象。`AI_API_KEY` 留空、网络不通或调用超时都会自动降级，主流程不受影响。填好 key 并确认 `AI_BASE_URL` 可达即可走真实大模型。

**Q：前端页面空白 / 404**
A：确认访问的是 8000 端口（Docker 单端口托管前端），不是 5173（那是本地 Vite 开发端口）。看 `docker compose logs app` 是否有前端产物加载错误。

**Q：清空数据卷后表没了**
A：正常。重新 `docker compose up -d --build`，app 启动会自动 `alembic upgrade head` 重建完整表结构。

## 健康检查

`GET http://127.0.0.1:8000/healthz` 返回 `{"status":"ok"}` 表示服务存活。Docker HEALTHCHECK 和 compose 的 `depends_on: condition: service_healthy` 都依赖它。
