from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field

TicketStatus = Literal["pending", "processing", "resolved", "closed"]


class TicketCreate(BaseModel):
    """创建工单的请求体"""
    title: str = Field(min_length=2, max_length=100, description="工单标题")
    content: str = Field(min_length=1, description="问题描述")
    priority: int = Field(default=2, ge=1, le=3, description="优先级：1高 2中 3低")


class TicketStatusUpdate(BaseModel):
    """修改工单状态的请求体"""
    status: TicketStatus = Field(description="目标状态")


class TicketOut(BaseModel):
    """工单接口返回的字段"""
    # from_attributes=True 让 Pydantic 能从 SQLAlchemy ORM 对象里读取字段
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    priority: int
    status: str
    created_at: datetime
    updated_at: datetime
    sla_deadline: datetime

    # 第 9 步：AI 分类结果，旧工单可能为空
    category: str | None = None
    summary: str | None = None
    ai_source: str | None = None

    @computed_field
    @property
    def is_overdue(self) -> bool:
        """已解决/已关闭的工单不算逾期；其余状态超过 SLA 截止时间即逾期"""
        if self.status in ("resolved", "closed"):
            return False
        return datetime.now() > self.sla_deadline
