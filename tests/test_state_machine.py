import pytest

CASES = [
    # (起始状态, 目标状态, 期望状态码)
    ("pending", "processing", 200),   # 受理
    ("pending", "resolved", 409),     # 不能跳过处理中
    ("pending", "closed", 409),       # 不能直接关闭
    ("processing", "resolved", 200),  # 处理完成
    ("processing", "pending", 409),   # 不能退回
    ("processing", "closed", 409),    # 不能跳过已解决
    ("resolved", "closed", 200),      # 客户确认关闭
    ("resolved", "processing", 409),  # 不能回退
    ("closed", "pending", 409),       # 关闭后不可重开
    ("closed", "processing", 409),
]


def _drive_to(client, ticket_id: int, status: str) -> None:
    """把工单推进到指定状态（只能沿合法路径走）"""
    path = {
        "pending": [],
        "processing": ["processing"],
        "resolved": ["processing", "resolved"],
        "closed": ["processing", "resolved", "closed"],
    }[status]
    for s in path:
        r = client.patch(f"/api/v1/tickets/{ticket_id}/status", json={"status": s})
        assert r.status_code == 200, f"准备状态失败: {s} -> {r.text}"


@pytest.mark.parametrize("start,target,expected", CASES)
def test_status_transition(client, start, target, expected):
    created = client.post(
        "/api/v1/tickets",
        json={"title": "状态机测试", "content": "内容"},
    ).json()
    ticket_id = created["id"]
    _drive_to(client, ticket_id, start)

    r = client.patch(f"/api/v1/tickets/{ticket_id}/status", json={"status": target})
    assert r.status_code == expected

    if expected == 200:
        assert r.json()["status"] == target
    else:
        # 409 的响应里要能看出为什么被拒
        assert "非法状态跃迁" in r.json()["detail"]


def test_invalid_status_value(client):
    """status 只能是四个枚举值之一，其他值由 Pydantic 拦下"""
    created = client.post(
        "/api/v1/tickets",
        json={"title": "非法状态", "content": "内容"},
    ).json()
    r = client.patch(
        f"/api/v1/tickets/{created['id']}/status", json={"status": "flying"}
    )
    assert r.status_code == 422


def test_patch_missing_ticket_returns_404(client):
    r = client.patch("/api/v1/tickets/999999/status", json={"status": "processing"})
    assert r.status_code == 404
