"""第 11 步：统计看板的聚合结果。"""
from __future__ import annotations

from pydantic import BaseModel


class DailyCount(BaseModel):
    date: str  # YYYY-MM-DD
    count: int


class StatsOut(BaseModel):
    total: int
    status_counts: dict[str, int]
    priority_counts: dict[str, int]
    overdue_count: int
    last_7_days: list[DailyCount]
