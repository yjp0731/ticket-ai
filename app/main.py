from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import settings
from app.db import Base, engine

# 前端构建产物（Docker 多阶段构建时把 frontend/dist 拷到这里）
STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 开发环境（SQLite）沿用 create_all 建表，简单省事；
    # 生产（PostgreSQL）交给启动命令里的 alembic upgrade head，不在这里建表。
    if settings.DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.APP_NAME, version="0.1.0", lifespan=lifespan)


@app.get("/healthz", tags=["system"])
def healthz():
    return {"status": "ok"}


app.include_router(api_router, prefix="/api/v1")

# ---- 托管前端：单端口同时提供 API 和页面（仅当构建产物存在时）----
# 本地开发用 Vite 的 5173，没有 static 目录，下面整段自动跳过，不影响开发。
if (STATIC_DIR / "index.html").is_file():
    if (STATIC_DIR / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        # /api 开头的未知路径返回 404 JSON，不要把前端首页当接口返回
        if full_path.startswith("api/") or full_path == "api":
            return JSONResponse(status_code=404, content={"detail": "Not Found"})
        return FileResponse(STATIC_DIR / "index.html")
