"""第 9 步：AI 分类接入的验收测试。

四条链路全部用 monkeypatch 替换 app.services.ai._call_llm，
绝不发真实网络请求；验证正常分类、超时降级、报错降级、手动重跑。
"""
import httpx

from app.services import ai as ai_service
from app.services.ai import Classification


def _created_id(client) -> int:
    """辅助：造一张普通工单，返回它的 id。"""
    r = client.post(
        "/api/v1/tickets",
        json={"title": "打印机卡纸", "content": "3 楼打印机连续卡纸", "priority": 2},
    )
    assert r.status_code == 201
    return r.json()["id"]


def test_classify_success(client, monkeypatch):
    """正常分类：AI 返回合法结果时写回 ai 来源。"""
    def fake_call(title, content):
        return Classification(category="硬件故障", summary="打印机连续卡纸", source="ai")

    monkeypatch.setattr(ai_service, "_call_llm", fake_call)

    tid = _created_id(client)
    body = client.get(f"/api/v1/tickets/{tid}").json()
    assert body["category"] == "硬件故障"
    assert body["summary"] == "打印机连续卡纸"
    assert body["ai_source"] == "ai"


def test_classify_timeout_fallback(client, monkeypatch):
    """超时降级：AI 超时不抛给用户，接口仍 201，走规则分类。"""
    def fake_call(title, content):
        raise httpx.TimeoutException("mock timeout")

    monkeypatch.setattr(ai_service, "_call_llm", fake_call)

    # 标题含"打印机" → 规则表命中"硬件故障"
    tid = _created_id(client)
    body = client.get(f"/api/v1/tickets/{tid}").json()
    assert body["ai_source"] == "fallback"
    assert body["category"] == "硬件故障"


def test_classify_error_fallback(client, monkeypatch):
    """报错降级：AI 返回非法/抛异常时同样降级，主流程不受影响。"""
    def fake_call(title, content):
        raise RuntimeError("mock ai error")

    monkeypatch.setattr(ai_service, "_call_llm", fake_call)

    r = client.post(
        "/api/v1/tickets",
        json={"title": "网络断了", "content": "办公室无法上网", "priority": 1},
    )
    assert r.status_code == 201  # 关键：AI 挂掉也照常创建
    body = client.get(f"/api/v1/tickets/{r.json()['id']}").json()
    assert body["ai_source"] == "fallback"
    assert body["category"] == "网络故障"


def test_manual_reclassify(client, monkeypatch):
    """手动重跑：POST /{id}/classify 可用新的 AI 结果覆盖旧分类。"""
    # 第一次创建：先让它降级
    monkeypatch.setattr(
        ai_service, "_call_llm",
        lambda title, content: (_ for _ in ()).throw(RuntimeError("down")),
    )
    tid = _created_id(client)
    assert client.get(f"/api/v1/tickets/{tid}").json()["ai_source"] == "fallback"

    # 第二次手动重跑：换成成功结果
    monkeypatch.setattr(
        ai_service, "_call_llm",
        lambda title, content: Classification(category="软件故障", summary="重跑摘要", source="ai"),
    )
    r = client.post(f"/api/v1/tickets/{tid}/classify")
    assert r.status_code == 200
    assert r.json()["category"] == "软件故障"
    assert r.json()["ai_source"] == "ai"
