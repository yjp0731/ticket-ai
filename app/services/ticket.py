import logging
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ticket import Ticket
from app.schemas.ticket import TicketCreate
from app.services import ai as ai_service

logger = logging.getLogger(__name__)

# 各优先级对应的 SLA 响应时长（小时）：高 4h / 中 24h / 低 72h
SLA_HOURS = {1: 4, 2: 24, 3: 72}

# 状态机：key 是当前状态，value 是允许跳转到的目标状态
# 只允许单向推进，不允许回退或跳跃
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"processing"},
    "processing": {"resolved"},
    "resolved": {"closed"},
    "closed": set(),
}

STATUS_LABELS = {
    "pending": "待受理",
    "processing": "处理中",
    "resolved": "已解决",
    "closed": "已关闭",
}


def calc_sla_deadline(priority: int, base: datetime | None = None) -> datetime:
    """按优先级计算 SLA 截止时间"""
    hours = SLA_HOURS.get(priority, 24)
    return (base or datetime.now()) + timedelta(hours=hours)


def create_ticket(db: Session, payload: TicketCreate, created_by: int | None = None) -> Ticket:
    # 用同一个 now 推导创建时间和 SLA 截止时间，避免两者差出微秒
    now = datetime.now()
    ticket = Ticket(
        title=payload.title,
        content=payload.content,
        priority=payload.priority,
        status="pending",
        created_at=now,
        updated_at=now,
        sla_deadline=calc_sla_deadline(payload.priority, now),
        created_by=created_by,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def list_tickets(db: Session, customer_id: int | None = None) -> list[Ticket]:
    """列出工单。customer_id 不为 None 时只看该用户自己创建的工单。"""
    stmt = select(Ticket).where(Ticket.is_deleted.is_(False))
    if customer_id is not None:
        stmt = stmt.where(Ticket.created_by == customer_id)
    stmt = stmt.order_by(Ticket.id.desc())
    return list(db.execute(stmt).scalars().all())


def get_ticket_or_404(db: Session, ticket_id: int) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None or ticket.is_deleted:
        raise HTTPException(status_code=404, detail="ticket not found")
    return ticket


def change_status(db: Session, ticket: Ticket, target_status: str) -> Ticket:
    """按状态机规则修改状态，非法跃迁返回 409"""
    allowed = ALLOWED_TRANSITIONS.get(ticket.status, set())
    if target_status not in allowed:
        raise HTTPException(
            status_code=409,
            detail=(
                f"非法状态跃迁：{ticket.status}（{STATUS_LABELS.get(ticket.status, ticket.status)}）"
                f" → {target_status}（{STATUS_LABELS.get(target_status, target_status)}）；"
                f"当前允许的目标状态：{sorted(allowed) or '无'}"
            ),
        )
    ticket.status = target_status
    db.commit()
    db.refresh(ticket)
    return ticket


def apply_classification(db: Session, ticket: Ticket) -> Ticket:
    """给单个工单跑分类并写回三列（category / summary / ai_source）。

    供后台任务与手动重跑接口共用。ai.classify 内部已保证任何异常都降级，
    这里再兜一层 try，确保分类链路绝对不影响工单主流程。
    """
    try:
        result = ai_service.classify(ticket.title, ticket.content)
        ticket.category = result.category
        ticket.summary = result.summary
        ticket.ai_source = result.source
        db.commit()
        db.refresh(ticket)
    except Exception as exc:  # 兜底的兜底：连写库失败也不能让主流程崩
        db.rollback()
        logger.warning("工单 %s 分类写回失败：%s", ticket.id, exc)
    return ticket
