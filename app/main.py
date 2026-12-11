from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import settings
from app.db import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时按模型定义建表（表已存在则跳过）
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.APP_NAME, version="0.1.0", lifespan=lifespan)


@app.get("/healthz", tags=["system"])
def healthz():
    return {"status": "ok"}


app.include_router(api_router, prefix="/api/v1")
