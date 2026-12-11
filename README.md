# Ticket AI · 智能工单系统

[![CI](https://github.com/yjp0731/ticket-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/yjp0731/ticket-ai/actions/workflows/ci.yml)

> 一个能提交、流转、AI 自动分类、带权限与统计看板的工单系统。FastAPI + Vue3，生产用 PostgreSQL。

## 一句话介绍

用户提交工单 → AI 自动分类打标（失败自动降级）→ 客服/管理员按状态机推进处理 → 看板实时统计，全程 JWT 鉴权、SLA 超时预警。

## 架构图

```
浏览器
  │  Vue3 (Vite) ── 登录页/工单列表/详情/统计看板
  │  axios: token 拦截器 + 401 自动登出
  ▼
FastAPI (单端口 8000)
  │  ├─ /api/v1/auth     注册 / 登录（JWT + bcrypt）
  │  ├─ /api/v1/tickets  工单增删改查 + 状态机 + AI 分类
  │  ├─ /api/v1/stats    统计聚合（按角色过滤）
  │  └─ /assets, /       托管前端构建产物（SPA）
  │  分层：路由 → service → model，依赖注入
  ▼
PostgreSQL 16  ←  Alembic 迁移管理表结构
  │  数据卷 pgdata 持久化
```

**技术栈**：Python 3.11 / FastAPI / SQLAlchemy / Alembic / PostgreSQL · Vue3 / Vite / Element Plus / ECharts / axios

## 快速启动（3 条命令）

换一台机器，装好 Docker 后：

```powershell
# 1. 生成配置（按注释改掉密码和密钥）
Copy-Item .env.example .env

# 2. 构建并启动（app + postgres，自动跑迁移）
docker compose up -d --build

# 3. 验证
curl http://127.0.0.1:8000/healthz     # {"status":"ok"}
```

打开浏览器访问 **http://127.0.0.1:8000** 即可看到前端页面。注册时可选 `customer / agent / admin` 三种角色体验权限差异。

> compose 会等 PostgreSQL 健康检查通过才启动 app；app 启动时执行 `alembic upgrade head` 自动建表，清空数据卷后重新 up 也能重建出完整表结构。

## AI 分类（已接 DeepSeek）

工单创建后由大模型自动分类并生成摘要，失败自动降级为关键词规则，主流程不受影响。当前部署接的是 DeepSeek，配置只在本机 `.env`（**key 绝不提交**）：

| 配置项 | 值 |
|---|---|
| `AI_API_KEY` | 你的 DeepSeek key |
| `AI_BASE_URL` | `https://api.deepseek.com/v1` |
| `AI_MODEL` | `deepseek-chat` |
| `AI_TIMEOUT` | `10.0` |

留空 `AI_API_KEY` 即回到规则降级基线。用的是 OpenAI 兼容协议，换厂商只改 `.env`、代码不动；改完需 `docker compose up -d app` 重建容器才生效。30 条样本实测准确率 100%、兜底率 0%，详见 `docs/ai-eval.md`；接入与排障见 `docs/ops.md`。

## 本地开发（不用 Docker）

需要两个终端：

```powershell
# 终端 A：后端（SQLite，无需 PostgreSQL）
E:\开发\python.exe -m uvicorn app.main:app --reload --port 8000

# 终端 B：前端
cd frontend
npm install
npm run dev
```

浏览器开 `http://127.0.0.1:5173`。Vite 把 `/api` 代理到后端 8000。

## 常用命令

```powershell
# 后端测试（40 passed）
E:\开发\python.exe -m pytest -q

# AI 效果评估
E:\开发\python.exe scripts/eval_ai.py

# 前端构建
cd frontend && npm run build

# 数据库迁移（本地 SQLite）
E:\开发\python.exe -m alembic upgrade head
E:\开发\python.exe -m alembic downgrade base

# Docker
docker compose up -d --build       # 启动
docker compose logs -f app         # 看日志
docker compose down                # 停止（保留数据）
docker compose down -v             # 停止并清空数据卷
```

## 文档

- `docs/api.md` —— 接口文档
- `docs/ops.md` —— 运维手册（改配置、备份、故障排查）
- `docs/ai-eval.md` —— AI 分类效果评估报告
- `TicketAI项目开发学习文档.md`（在上级目录）—— 分步骤开发与交接记录
