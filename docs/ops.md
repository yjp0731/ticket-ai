# 运维手册

## 配置

所有配置外置到 `.env`，镜像里不含任何密钥。改完配置需**重建容器**才生效（`docker compose up -d app`；`restart` 不会刷新已注入的环境变量）。

| 配置项 | 说明 | 生产要求 |
|---|---|---|
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | 数据库连接 | **必须改掉默认密码** |
| `JWT_SECRET` | JWT 签名密钥 | **必须换成随机强密钥** |
| `JWT_EXPIRE_MINUTES` | token 有效期（分钟） | 按需 |
| `AI_API_KEY` | 大模型 key，留空走规则降级 | 按需；**当前已接 DeepSeek，只存本机 `.env`** |
| `AI_BASE_URL` / `AI_MODEL` | OpenAI 兼容接口 | 当前 `https://api.deepseek.com/v1` / `deepseek-chat` |
| `AI_TIMEOUT` | AI 调用超时秒数，超时降级 | 代码默认 3，本机 `.env=10`；compose 已透传 |
| `APP_NAME` / `DEBUG` | 应用名 / 调试模式 | 生产 `DEBUG=false` |

生成随机 JWT 密钥：

```powershell
python -c "import secrets;print(secrets.token_urlsafe(32))"
```

## AI 大模型接入（2026-12-11 实测）

项目用 OpenAI 兼容的 `chat/completions` 协议，换厂商只改 `.env`，代码不动。当前接的是 **DeepSeek**：

```dotenv
AI_API_KEY=<你的 DeepSeek key>          # 只放本机 .env，绝不提交
AI_BASE_URL=https://api.deepseek.com/v1
AI_MODEL=deepseek-chat
AI_TIMEOUT=10.0
```

- `.env` 已被 gitignore 排除；`.env.*` 备份同样排除，`.env.example` 作为模板保留（**模板里不要填真实 key**）。
- 生效方式：`docker compose up -d app` 重建 app 容器（compose 用 `${AI_*:‑...}` 从 `.env` 插值注入）。
- **容器内直连 `api.deepseek.com` 实测可达**（无 key 请求 `/v1/models` 返回 401 认证挑战），境内域名**不需要代理**。这与拉 Docker Hub 镜像、pip 装包不同，那两步才需要镜像站 / 国内源。
- 验证是否走真实 AI：`POST /api/v1/tickets/{id}/classify`（agent/admin）返回 `ai_source: "ai"` 即成功；`"fallback"` 表示已降级。
- 批量效果评估：`E:\开发\python.exe scripts/eval_ai.py`，30 条样本，实测准确率 100%、兜底率 0%、平均 1.12s。详见 `docs/ai-eval.md`。
- 降级是设计内的兜底：key 失效、网络不通、超时、返回格式异常都会自动切回关键词规则分类，主流程不报错。

## 启动与停止

```powershell
docker compose up -d --build     # 构建 + 启动（首次或改代码后）
docker compose up -d app         # 只改 .env / compose 时重建 app，配置才生效
docker compose ps                # 看服务状态与健康检查
docker compose logs -f app       # 实时看应用日志
docker compose logs -f db        # 实时看数据库日志
docker compose restart app       # 只重启应用（不刷新环境变量）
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

4. **AI 大模型接口**：`api.deepseek.com` 是境内域名，容器内直连即可，不用配代理、不用镜像站。若换成境外服务（如 `api.openai.com`），才需要给容器配 `HTTP_PROXY` / `HTTPS_PROXY`，且注意宿主机代理端口可能是动态注入的，不能写死。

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
A：当前部署已接 DeepSeek，正常应返回 `ai_source: "ai"`。按顺序排查：① `.env` 的 `AI_API_KEY` 是否填了，且改完有没有 `docker compose up -d app` 重建（`restart` 不刷新环境变量）；② `docker compose logs app` 里的 WARNING 降级原因（401 / 超时 / 解析失败）；③ 容器内探测 `api.deepseek.com/v1/models` 能否拿到 401，拿到即网络通；④ `AI_TIMEOUT` 是否过短。留空 key 时全部走规则属预期行为。

**Q：前端页面空白 / 404**
A：确认访问的是 8000 端口（Docker 单端口托管前端），不是 5173（那是本地 Vite 开发端口）。看 `docker compose logs app` 是否有前端产物加载错误。

**Q：清空数据卷后表没了**
A：正常。重新 `docker compose up -d --build`，app 启动会自动 `alembic upgrade head` 重建完整表结构。

## 健康检查

`GET http://127.0.0.1:8000/healthz` 返回 `{"status":"ok"}` 表示服务存活。Docker HEALTHCHECK 和 compose 的 `depends_on: condition: service_healthy` 都依赖它。
