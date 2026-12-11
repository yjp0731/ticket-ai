from datetime import datetime, timedelta

import pytest

from app.services.ticket import SLA_HOURS, calc_sla_deadline


def test_sla_hours_by_priority():
    assert SLA_HOURS == {1: 4, 2: 24, 3: 72}


@pytest.mark.parametrize("priority,hours", [(1, 4), (2, 24), (3, 72)])
def test_calc_sla_deadline(priority, hours):
    base = datetime(2026, 1, 1, 9, 0, 0)
    deadline = calc_sla_deadline(priority, base)
    assert deadline == base + timedelta(hours=hours)


def test_sla_deadline_set_on_create(client):
    for priority, hours in [(1, 4), (2, 24), (3, 72)]:
        r = client.post(
            "/api/v1/tickets",
            json={"title": f"优先级{priority}", "content": "内容", "priority": priority},
        )
        body = r.json()
        created = datetime.fromisoformat(body["created_at"])
        deadline = datetime.fromisoformat(body["sla_deadline"])
        assert deadline - created == timedelta(hours=hours)


def test_resolved_ticket_not_overdue(client, db_session):
    """已解决的工单即使超过 SLA 也不算逾期"""
    from app.models.ticket import Ticket

    created = client.post(
        "/api/v1/tickets",
        json={"title": "超时工单", "content": "内容", "priority": 1},
    ).json()
    ticket = db_session.get(Ticket, created["id"])
    ticket.sla_deadline = datetime.now() - timedelta(hours=10)  # 手工制造逾期
    db_session.commit()

    # 未解决 -> 逾期
    r = client.get(f"/api/v1/tickets/{created['id']}")
    assert r.json()["is_overdue"] is True

    # 推进到已解决 -> 不再算逾期
    client.patch(f"/api/v1/tickets/{created['id']}/status", json={"status": "processing"})
    client.patch(f"/api/v1/tickets/{created['id']}/status", json={"status": "resolved"})
    r = client.get(f"/api/v1/tickets/{created['id']}")
    assert r.json()["is_overdue"] is False
