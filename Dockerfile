# ---------- 阶段 1：构建前端 ----------
FROM node:22-alpine AS frontend-builder
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build
# 产物在 /frontend/dist

# ---------- 阶段 2：运行后端 ----------
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# 系统依赖：curl 给 HEALTHCHECK 用
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*

# 先装依赖（利用 Docker 层缓存：依赖不变就不重装）
# PIP_INDEX_URL 默认走清华源（国内网络可直连）；国外网络可在 build 时覆盖：
#   docker compose build --build-arg PIP_INDEX_URL=https://pypi.org/simple
ARG PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
COPY requirements.txt ./
RUN pip install --no-cache-dir --index-url "$PIP_INDEX_URL" -r requirements.txt

# 复制后端代码
COPY app/ ./app/
COPY alembic.ini ./
COPY migrations/ ./migrations/

# 复制前端构建产物到 app/static，由后端统一托管（单端口 8000）
COPY --from=frontend-builder /frontend/dist ./app/static

# 非 root 用户运行
RUN useradd -m -u 10001 appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# 健康检查指向 /healthz
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/healthz',timeout=2)" || exit 1

# 启动：先跑数据库迁移，再起服务（迁移幂等，重复执行安全）
CMD sh -c "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"
