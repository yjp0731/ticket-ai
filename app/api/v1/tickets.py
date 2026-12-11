from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_role
from app.db import get_db
from app.models.user import ROLE_AGENT, ROLE_ADMIN, ROLE_CUSTOMER, User
from app.schemas.ticket import TicketCreate, TicketOut, TicketStatusUpdate
from app.services import ticket as ticket_service

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("", response_model=TicketOut, status_code=201)
def create_ticket(
    payload: TicketCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(require_role([ROLE_CUSTOMER, ROLE_AGENT, ROLE_ADMIN])),
):
    ticket = ticket_service.create_ticket(db, payload, created_by=user.id)
    # 分类放进后台任务：创建接口立刻返回 201，不阻塞在 AI 调用上
    background_tasks.add_task(ticket_service.apply_classification, db, ticket)
    return ticket


@router.get("", response_model=list[TicketOut])
def list_tickets(
    db: Session = Depends(get_db),
    user: User = Depends(require_role([ROLE_CUSTOMER, ROLE_AGENT, ROLE_ADMIN])),
):
    # customer 只看自己的工单；agent/admin 看全部
    customer_id = None if user.role in (ROLE_AGENT, ROLE_ADMIN) else user.id
    return ticket_service.list_tickets(db, customer_id=customer_id)


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return ticket_service.get_ticket_or_404(db, ticket_id)


@router.post("/{ticket_id}/classify", response_model=TicketOut)
def classify_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_role([ROLE_AGENT, ROLE_ADMIN])),
):
    """手动重跑分类（agent/admin）：AI 结果不理想时可主动刷新。"""
    ticket = ticket_service.get_ticket_or_404(db, ticket_id)
    return ticket_service.apply_classification(db, ticket)


@router.patch("/{ticket_id}/status", response_model=TicketOut)
def update_ticket_status(
    ticket_id: int,
    payload: TicketStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role([ROLE_AGENT, ROLE_ADMIN])),
):
    ticket = ticket_service.get_ticket_or_404(db, ticket_id)
    return ticket_service.change_status(db, ticket, payload.status)
