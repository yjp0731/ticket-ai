from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.user import User  # noqa: F401 —— 确保 users 表先于 tickets 注册到 metadata


class Ticket(Base):
    """工单表"""

    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    content: Mapped[str] = mapped_column(String(1000), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=2)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now
    )
    # SLA 截止时间：创建时按优先级算出来，超时未解决即视为逾期
    sla_deadline: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # 第 10 步：创建人（外键关联 users.id）
    # nullable=True 兼容：旧数据 / 无认证场景（第 10 步前创建的工单）
    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )

    # 第 9 步：AI 分类结果（category 分类 / summary 摘要 / ai_source 来源标记）
    # nullable=True 是为了兼容旧库：新列允许已有行为空
    category: Mapped[str | None] = mapped_column(String(30), nullable=True)
    summary: Mapped[str | None] = mapped_column(String(500), nullable=True)
    ai_source: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # 内部字段：数据库里有，但不能出现在接口返回里
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    internal_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
