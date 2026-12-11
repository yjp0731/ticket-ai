"""第 11 步：统计看板接口测试。"""
from datetime import datetime, timedelta

from app.models.ticket import Ticket


def _add_ticket(db, title, status="pending", priority=2, created_by=None, days_ago=0):
    now = datetime.now() - timedelta(days=days_ago)
    t = Ticket(
        title=title,
        content=title,
        priority=priority,
        status=status,
        created_at=now,
        updated_at=now,
        sla_deadline=now + timedelta(hours=24),
        created_by=created_by,
    )
    db.add(t)
    db.commit()
    return t


def test_stats_aggregates_status_and_priority(client, db_session):
    """总数 / 状态分布 / 优先级分布 / 近7日柱图都正确"""
    _add_ticket(db_session, "工单A", status="pending", priority=1)
    _add_ticket(db_session, "工单B", status="processing", priority=2)
    _add_ticket(db_session, "工单C", status="resolved", priority=2)
    _add_ticket(db_session, "工单D", status="pending", priority=2, days_ago=3)

    r = client.get("/api/v1/stats")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 4
    assert body["status_counts"] == {"pending": 2, "processing": 1, "resolved": 1, "closed": 0}
    assert body["priority_counts"] == {"1": 1, "2": 3, "3": 0}
    assert len(body["last_7_days"]) == 7  # 每天一根柱，缺数据补 0
    assert sum(d["count"] for d in body["last_7_days"]) == 4  # 近7日覆盖所有工单


def test_stats_customer_only_sees_own(client, db_session, admin_user):
    """customer 的统计只含自己建的工单"""
    _add_ticket(db_session, "我的", created_by=admin_user.id)
    _add_ticket(db_session, "别人的", created_by=admin_user.id + 999)

    # 直接调 service 按 customer_id 过滤，避免依赖注入复杂性
    from app.services.stats import get_stats

    mine = get_stats(db_session, customer_id=admin_user.id)
    assert mine["total"] == 1

    all_stats = get_stats(db_session)
    assert all_stats["total"] == 2


def test_stats_overdue_count(client, db_session):
    """逾期数：未解决且过了 SLA 截止时间"""
    now = datetime.now()
    overdue = Ticket(
        title="逾期单", content="x", priority=2, status="pending",
        created_at=now - timedelta(days=2), updated_at=now - timedelta(days=2),
        sla_deadline=now - timedelta(hours=1),
    )
    db_session.add(overdue)
    db_session.commit()
    r = client.get("/api/v1/stats")
    assert r.json()["overdue_count"] == 1


def test_stats_requires_auth(anon_client):
    """未登录访问统计接口返回 401"""
    assert anon_client.get("/api/v1/stats").status_code == 401
