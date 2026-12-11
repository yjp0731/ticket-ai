"""第 9 步：AI 分类服务。

职责：调大模型给工单分类 + 生成摘要；任何异常（超时 / HTTP 报错 / 解析失败 /
未配置 key）都降级为"标题关键词规则分类"，保证主流程零阻塞、绝不向调用方抛异常。

测试时用 monkeypatch 替换 `_call_llm` 即可控制成功 / 超时 / 报错三种路径，
不会发任何真实网络请求。
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

# 规则降级的关键词表：命中即归类，字典顺序即优先级
CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "账号问题": ("登录", "密码", "账号", "注册", "权限", "解锁", "锁定"),
    "网络故障": ("网络", "断网", "wifi", "无线", "网速", "连不上", "dns", "ip"),
    "硬件故障": ("打印机", "卡纸", "屏幕", "显示器", "硬件", "电源", "死机", "硬盘"),
    "软件故障": ("软件", "安装", "报错", "崩溃", "系统", "蓝屏", "闪退"),
    "账单问题": ("账单", "发票", "付款", "退款", "收费", "价格", "充值"),
}
DEFAULT_CATEGORY = "其他"
VALID_CATEGORIES = set(CATEGORY_KEYWORDS) | {DEFAULT_CATEGORY}

# 成本估算单价（美元 / 千 token），供 scripts/eval_ai.py 计算"单次调用成本"
PRICE_INPUT_PER_1K_USD = 0.00015
PRICE_OUTPUT_PER_1K_USD = 0.0006


@dataclass(frozen=True)
class Classification:
    """一次分类的结果。source 为 "ai" 或 "fallback"。"""

    category: str
    summary: str
    source: str


def rule_based_classify(title: str, content: str) -> Classification:
    """兜底方案：标题关键词匹配，零网络、永不失败。"""
    text = (title or "").lower()
    category = DEFAULT_CATEGORY
    for cat, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            category = cat
            break
    # 摘要兜底：直接截取问题描述，够用且不需要 AI
    summary = (content or title or "").strip()[:80]
    return Classification(category=category, summary=summary, source="fallback")


def _call_llm(title: str, content: str) -> Classification:
    """真正调用 OpenAI 兼容的 chat/completions。

    这是唯一会碰网络的函数，也是测试唯一的 monkeypatch 点。
    """
    if not settings.AI_API_KEY:
        raise RuntimeError("AI_API_KEY 未配置")

    url = settings.AI_BASE_URL.rstrip("/") + "/chat/completions"
    prompt = (
        "你是售后工单分类助手。请给出分类和摘要，只返回 JSON："
        '{"category": "...", "summary": "..."}。'
        f"可选分类：{', '.join(sorted(VALID_CATEGORIES))}。"
        f"\n标题：{title}\n内容：{content}"
    )
    with httpx.Client(timeout=settings.AI_TIMEOUT) as client:
        resp = client.post(
            url,
            headers={"Authorization": f"Bearer {settings.AI_API_KEY}"},
            json={
                "model": settings.AI_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    text = data["choices"][0]["message"]["content"].strip()
    # 兼容模型偶尔包 ```json ... ``` 的情况
    text = text.strip("`").strip()
    if text.lower().startswith("json"):
        text = text[4:].strip()
    parsed = json.loads(text)
    category = str(parsed.get("category", "")).strip()
    summary = str(parsed.get("summary", "")).strip()
    if category not in VALID_CATEGORIES or not summary:
        raise ValueError("AI 返回结果不合法")
    return Classification(category=category, summary=summary[:500], source="ai")


def classify(title: str, content: str) -> Classification:
    """主入口：先试 AI，任何异常都降级，绝不给调用方抛异常。"""
    try:
        return _call_llm(title, content)
    except Exception as exc:  # 超时 / HTTP 错误 / 解析失败 / 未配置 key 一律降级
        logger.warning("AI 分类失败，降级为规则分类：%s", exc)
        return rule_based_classify(title, content)
