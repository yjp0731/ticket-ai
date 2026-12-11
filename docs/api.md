# Ticket AI 接口文档

Base URL：本地开发 `http://127.0.0.1:8000/api/v1`，Docker 部署 `http://127.0.0.1:8000/api/v1`。

- 除注册/登录外，所有接口都要请求头 `Authorization: Bearer <access_token>`
- 未带或失效 token → `401`；角色不足 → `403`
- 交互式文档：启动后访问 `http://127.0.0.1:8000/docs`

## 角色权限

| 角色 | 创建工单 | 看工单 | 改状态 / 重跑分类 | 看统计 |
|---|---|---|---|---|
| customer | ✅ | 仅自己的 | ❌ | 仅自己的 |
| agent | ✅ | 全部 | ✅ | 全部 |
| admin | ✅ | 全部 | ✅（含关单） | 全部 |

## 认证 `/auth`

### POST /auth/register —— 注册

请求体：

```json
{ "username": "zhangsan", "password": "secret123", "role": "customer" }
```

- `username`：3-50 字符；`password`：6-100 字符
- `role`：`customer` / `agent` / `admin`，默认 `customer`（演示项目允许自选，生产应移除）

响应 `201`：

```json
{ "access_token": "eyJ...", "token_type": "bearer", "role": "customer", "username": "zhangsan" }
```

用户名已存在 → `409`。

### POST /auth/login —— 登录

请求体：`{ "username": "zhangsan", "password": "secret123" }`

响应 `200`：同上 token 结构。用户名或密码错误 → `401`；账号禁用 → `403`。

## 工单 `/tickets`

### GET /tickets —— 工单列表

无请求体。返回数组，按 id 倒序。customer 只看自己创建的。

字段见下方「工单对象」。

### POST /tickets —— 创建工单

```json
{ "title": "打印机卡纸", "content": "连续卡纸无法打印", "priority": 2 }
```

- `title`：2-100 字符；`content` 至少 1 字符；`priority`：1 高 / 2 中 / 3 低（默认 2）

响应 `201`：工单对象。创建后 AI 分类在后台异步执行，接口立即返回不阻塞；稍后刷新可见 `category` / `summary`。

### GET /tickets/{id} —— 工单详情

路径参数 `id` 为工单编号。不存在或已软删 → `404`。

### PATCH /tickets/{id}/status —— 修改状态（agent/admin）

```json
{ "status": "processing" }
```

状态机只允许单向推进：

```
pending → processing → resolved → closed
```

非法跃迁（回退/跳跃/重复）→ `409`，响应 detail 会说明当前允许的目标状态。

### POST /tickets/{id}/classify —— 手动重跑分类（agent/admin）

无请求体。AI 结果不理想时主动刷新分类，返回更新后的工单对象。

## 统计 `/stats`

### GET /stats —— 看板聚合

无请求体。customer 只统计自己的，agent/admin 全量。响应 `200`：

```json
{
  "total": 12,
  "status_counts": { "pending": 3, "processing": 4, "resolved": 3, "closed": 2 },
  "priority_counts": { "1": 2, "2": 8, "3": 2 },
  "overdue_count": 1,
  "last_7_days": [
    { "date": "2026-12-05", "count": 2 },
    { "date": "2026-12-06", "count": 0 }
  ]
}
```

`last_7_days` 固定 7 根柱（含今天、升序），无数据的日期补 0，前端无需猜测。

## 工单对象

```json
{
  "id": 1,
  "title": "打印机卡纸",
  "content": "连续卡纸无法打印",
  "priority": 2,
  "status": "pending",
  "created_at": "2026-12-11T09:00:00",
  "updated_at": "2026-12-11T09:00:00",
  "sla_deadline": "2026-12-12T09:00:00",
  "category": "设备故障",
  "summary": "打印机连续卡纸，无法打印",
  "ai_source": "fallback",
  "is_overdue": false
}
```

- `category` / `summary` / `ai_source`：AI 分类结果，可能为空（分类尚未完成或旧工单）
- `ai_source`：`ai`（大模型结果）/ `fallback`（规则兜底）
- `is_overdue`：计算字段，已解决/已关闭恒为 false；其余状态超过 SLA 截止时间为 true
- `created_by` / `is_deleted` / `internal_note` 是内部字段，不在接口返回

## SLA 规则

| 优先级 | SLA 时长 |
|---|---|
| 1（高） | 4 小时 |
| 2（中） | 24 小时 |
| 3（低） | 72 小时 |

## 系统

### GET /healthz —— 健康检查

响应 `{"status":"ok"}`。Docker healthcheck 与 compose depends_on 依赖此接口。
