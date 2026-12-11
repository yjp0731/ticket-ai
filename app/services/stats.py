"""第 11 步：看板聚合。纯 Python 聚合，演示数据量足够，逻辑一眼能看懂。"""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ticket import Ticket

STATUSES = ("pending", "processing", "resolved", "closed")
PRIORITIES = ("1", "2", "3")


def get_stats(db: Session, customer_id: int | None = None) -> dict:
    """汇总工单数据。customer_id 不为 None 时只统计该用户自己创建的工单。"""
    stmt = select(Ticket).where(Ticket.is_deleted.is_(False))
    if customer_id is not None:
        stmt = stmt.where(Ticket.created_by == customer_id)
    tickets = list(db.execute(stmt).scalars().all())

    status_counts = {s: 0 for s in STATUSES}
    priority_counts = {p: 0 for p in PRIORITIES}
    now = datetime.now()
    # 近 7 日（含今天），日期升序，缺数据的日期补 0，前端柱图不用猜
    daily = {(now.date() - timedelta(days=i)).isoformat(): 0 for i in range(6, -1, -1)}
    overdue_count = 0

    for t in tickets:
        if t.status in status_counts:
            status_counts[t.status] += 1
        p = str(t.priority)
        if p in priority_counts:
            priority_counts[p] += 1
        if t.status not in ("resolved", "closed") and t.sla_deadline < now:
            overdue_count += 1
        day = t.created_at.date().isoformat()
        if day in daily:
            daily[day] += 1

    return {
        "total": len(tickets),
        "status_counts": status_counts,
        "priority_counts": priority_counts,
        "overdue_count": overdue_count,
        "last_7_days": [{"date": d, "count": c} for d, c in daily.items()],
    }
