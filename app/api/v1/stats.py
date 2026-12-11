"""第 11 步：统计看板接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.db import get_db
from app.models.user import ROLE_ADMIN, ROLE_AGENT, ROLE_CUSTOMER
from app.schemas.stats import StatsOut
from app.services import stats as stats_service

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("", response_model=StatsOut)
def get_stats(
    db: Session = Depends(get_db),
    user=Depends(require_role([ROLE_CUSTOMER, ROLE_AGENT, ROLE_ADMIN])),
):
    """customer 只看自己工单的统计；agent/admin 看全量。"""
    customer_id = None if user.role in (ROLE_AGENT, ROLE_ADMIN) else user.id
    return stats_service.get_stats(db, customer_id=customer_id)
