from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.ticket import TicketCreate, TicketOut, TicketStatusUpdate
from app.services import ticket as ticket_service

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("", response_model=TicketOut, status_code=201)
def create_ticket(
    payload: TicketCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    ticket = ticket_service.create_ticket(db, payload)
    # 分类放进后台任务：创建接口立刻返回 201，不阻塞在 AI 调用上
    background_tasks.add_task(ticket_service.apply_classification, db, ticket)
    return ticket


@router.get("", response_model=list[TicketOut])
def list_tickets(db: Session = Depends(get_db)):
    return ticket_service.list_tickets(db)


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    return ticket_service.get_ticket_or_404(db, ticket_id)


@router.post("/{ticket_id}/classify", response_model=TicketOut)
def classify_ticket(ticket_id: int, db: Session = Depends(get_db)):
    """手动重跑分类：AI 结果不理想时可主动刷新分类。"""
    ticket = ticket_service.get_ticket_or_404(db, ticket_id)
    return ticket_service.apply_classification(db, ticket)


@router.patch("/{ticket_id}/status", response_model=TicketOut)
def update_ticket_status(
    ticket_id: int,
    payload: TicketStatusUpdate,
    db: Session = Depends(get_db),
):
    ticket = ticket_service.get_ticket_or_404(db, ticket_id)
    return ticket_service.change_status(db, ticket, payload.status)
