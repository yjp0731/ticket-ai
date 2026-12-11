"""第 9 步：AI 分类效果评估脚本。

跑 scripts/samples.json 里 30 条人工标注样本，输出四个量化指标：
  1. 分类准确率   预测 category == 标注 category 的比例
  2. 兜底率       ai_source == "fallback" 的比例
  3. 平均响应时延 单条分类的耗时（毫秒）
  4. 单次调用成本 按 token 粗估 + 单价算出的美元成本

运行：
  E:\\开发\\python.exe scripts/eval_ai.py

说明：没有配 AI_API_KEY 时会全部走规则降级，指标依然能算出——
这正好能量化"没接 AI 时"的基线，接上 AI 后再跑一次即可对比。
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

# 支持文档里的直接运行方式 `python scripts/eval_ai.py`：
# 这种跑法 sys.path 是 scripts/，需要手动把项目根目录加进去才能 import app
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import settings
from app.services import ai as ai_service
from app.services.ai import PRICE_INPUT_PER_1K_USD, PRICE_OUTPUT_PER_1K_USD

SAMPLES_PATH = Path(__file__).with_name("samples.json")


def estimate_tokens(text: str) -> int:
    """粗估 token 数：中文按 1 字/token，这里统一用 len 近似，够评估用。"""
    return max(1, len(text or ""))


def main() -> None:
    samples = json.loads(SAMPLES_PATH.read_text(encoding="utf-8"))
    assert len(samples) == 30, f"样本数应为 30，实际 {len(samples)}"

    correct = 0
    fallback = 0
    total_latency_ms = 0.0
    total_cost_usd = 0.0

    for sample in samples:
        title, content = sample["title"], sample["content"]
        start = time.perf_counter()
        result = ai_service.classify(title, content)  # 与生产完全同一入口
        total_latency_ms += (time.perf_counter() - start) * 1000

        if result.category == sample["expected_category"]:
            correct += 1
        if result.source == "fallback":
            fallback += 1
        else:
            # 只有真调了 AI 才计成本
            in_tokens = estimate_tokens(title + content)
            out_tokens = estimate_tokens(result.summary)
            total_cost_usd += (
                in_tokens / 1000 * PRICE_INPUT_PER_1K_USD
                + out_tokens / 1000 * PRICE_OUTPUT_PER_1K_USD
            )

    n = len(samples)
    mode = "AI" if settings.AI_API_KEY else "规则降级（未配置 AI_API_KEY）"
    print("=" * 46)
    print(f" AI 分类效果评估报告   样本数={n}   模式={mode}")
    print("=" * 46)
    print(f" 1. 分类准确率   : {correct / n:.1%}  ({correct}/{n})")
    print(f" 2. 兜底率       : {fallback / n:.1%}  ({fallback}/{n})")
    print(f" 3. 平均响应时延 : {total_latency_ms / n:.1f} ms")
    print(f" 4. 单次调用成本 : ${total_cost_usd / n:.6f}  (估算)")
    print("=" * 46)


if __name__ == "__main__":
    main()
