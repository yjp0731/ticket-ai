"""第 10 步：认证与角色权限测试（走真实 JWT 全链路）。"""
from app.db import Base
from app.models.user import User


def _register(anon_client, username, role):
    return anon_client.post(
        "/api/v1/auth/register",
        json={"username": username, "password": "secret123", "role": role},
    )


def _auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_and_login(anon_client):
    """注册返回 token，登录同一账号也能拿到 token"""
    r = _register(anon_client, "cust_a", "customer")
    assert r.status_code == 201
    assert r.json()["role"] == "customer"
    assert r.json()["access_token"]

    r = anon_client.post(
        "/api/v1/auth/login",
        json={"username": "cust_a", "password": "secret123"},
    )
    assert r.status_code == 200
    assert r.json()["access_token"]


def test_password_is_hashed_not_plaintext(anon_client, db_session):
    """数据库里 password_hash 必须是 bcrypt 串，绝不能是明文"""
    _register(anon_client, "hashuser", "customer")
    user = db_session.query(User).filter(User.username == "hashuser").one()
    assert user.password_hash != "secret123"
    assert user.password_hash.startswith("$2")  # bcrypt 特征


def test_patch_without_token_returns_401(anon_client):
    """不带 token 调 PATCH → 401"""
    r = anon_client.patch(
        "/api/v1/tickets/1/status", json={"status": "processing"}
    )
    assert r.status_code == 401


def test_patch_with_customer_token_returns_403(anon_client):
    """customer 的 token 调 PATCH → 403"""
    token = _register(anon_client, "cust_b", "customer").json()["access_token"]
    r = anon_client.patch(
        "/api/v1/tickets/1/status",
        json={"status": "processing"},
        headers=_auth_header(token),
    )
    assert r.status_code == 403


def test_patch_with_agent_token_returns_200(anon_client):
    """agent 的 token 调 PATCH → 200（先建工单再改状态）"""
    agent_token = _register(anon_client, "agent_b", "agent").json()["access_token"]
    h = _auth_header(agent_token)
    created = anon_client.post(
        "/api/v1/tickets",
        json={"title": "打印机卡纸", "content": "无法打印"},
        headers=h,
    ).json()
    r = anon_client.patch(
        f"/api/v1/tickets/{created['id']}/status",
        json={"status": "processing"},
        headers=h,
    )
    assert r.status_code == 200
    assert r.json()["status"] == "processing"


def test_customer_only_lists_own_tickets(anon_client):
    """customer 只能看到自己创建的工单，agent 看全部"""
    cust_token = _register(anon_client, "cust_c", "customer").json()["access_token"]
    agent_token = _register(anon_client, "agent_c", "agent").json()["access_token"]
    cust_h, agent_h = _auth_header(cust_token), _auth_header(agent_token)

    # customer 建 1 条
    anon_client.post(
        "/api/v1/tickets",
        json={"title": "我的工单", "content": "内容"},
        headers=cust_h,
    )
    # agent 建 1 条
    anon_client.post(
        "/api/v1/tickets",
        json={"title": "别人的工单", "content": "内容"},
        headers=agent_h,
    )

    mine = anon_client.get("/api/v1/tickets", headers=cust_h).json()
    all_tickets = anon_client.get("/api/v1/tickets", headers=agent_h).json()
    assert len(mine) == 1
    assert mine[0]["title"] == "我的工单"
    assert len(all_tickets) == 2
