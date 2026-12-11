"""Alembic 环境：复用 app 的 Base.metadata 与 DATABASE_URL。

关键：数据库地址从 app.core.config.settings 读，改 .env 就能从 SQLite 切到
PostgreSQL，代码不用动——这正是第 3 步配置外置的回报。
"""
from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import settings
from app.db import Base  # Base 上挂着所有模型的 metadata
import app.models  # noqa: F401 —— 确保 ticket / user 两张表都注册进 metadata

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _db_url() -> str:
    """优先用命令行 -x dburl=... 覆盖（CI/脚本用），否则用 .env 的配置。"""
    cmd_url = context.get_x_argument(as_dictionary=True).get("dburl")
    return cmd_url or settings.DATABASE_URL


def run_migrations_offline() -> None:
    """离线模式：只生成 SQL，不连数据库（alembic upgrade --sql）。"""
    context.configure(
        url=_db_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """在线模式：连库执行迁移。"""
    url = _db_url()
    connect_args = (
        {"check_same_thread": False} if url.startswith("sqlite") else {}
    )
    engine = create_engine(url, connect_args=connect_args, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
