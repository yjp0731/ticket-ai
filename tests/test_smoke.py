def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_create_ticket(client):
    r = client.post(
        "/api/v1/tickets",
        json={"title": "打印机卡纸", "content": "3楼打印机连续卡纸", "priority": 1},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["id"] >= 1
    assert body["status"] == "pending"
    assert "sla_deadline" in body
    assert body["is_overdue"] is False


def test_internal_fields_not_exposed(client):
    """内部字段绝不能出现在接口返回里"""
    r = client.post(
        "/api/v1/tickets",
        json={"title": "显示器黑屏", "content": "开机无信号"},
    )
    body = r.json()
    assert "internal_note" not in body
    assert "is_deleted" not in body


def test_create_ticket_invalid_priority(client):
    """优先级越界应被 Pydantic 拦下，返回 422"""
    r = client.post(
        "/api/v1/tickets",
        json={"title": "测试工单", "content": "内容", "priority": 9},
    )
    assert r.status_code == 422


def test_create_ticket_title_too_short(client):
    r = client.post("/api/v1/tickets", json={"title": "a", "content": "内容"})
    assert r.status_code == 422


def test_list_tickets(client):
    for i in range(3):
        client.post(
            "/api/v1/tickets",
            json={"title": f"工单{i}", "content": "内容", "priority": 2},
        )
    r = client.get("/api/v1/tickets")
    assert r.status_code == 200
    assert len(r.json()) == 3


def test_get_ticket_by_id(client):
    created = client.post(
        "/api/v1/tickets",
        json={"title": "网络断了", "content": "办公室无法上网"},
    ).json()
    r = client.get(f"/api/v1/tickets/{created['id']}")
    assert r.status_code == 200
    assert r.json()["title"] == "网络断了"


def test_get_missing_ticket_returns_404(client):
    r = client.get("/api/v1/tickets/999999")
    assert r.status_code == 404
