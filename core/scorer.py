"""LLM 相关性打分 + 摘要（Anthropic API）。

每条输出 {score, reason, summary, push_title, tags}，要求 LLM 只返回 JSON，
代码侧严格解析。第一版打分与摘要合并为一次调用（用快模型 haiku 控成本）。
独立运行：python core/scorer.py —— 有 API key 则真打分一条，否则只打印 prompt。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json  # noqa: E402

import httpx  # noqa: E402

from config import (  # noqa: E402
    ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, INTEREST_PROFILE, SCORE_MODEL,
)

API = f"{ANTHROPIC_BASE_URL}/v1/messages"   # 支持 DeepSeek 等 Anthropic 兼容网关

SYSTEM = f"""你是 AI 资讯相关性评审。用户兴趣画像：
{INTEREST_PROFILE}
对给定的一条资讯，只输出 JSON（无前后缀、无 markdown 围栏）：
{{"score": 0-10 的整数, "reason": "为什么值得看，一句话",
  "summary": "三句话中文摘要", "push_title": "≤20字推送标题",
  "tags": ["标签1","标签2"]}}
score 含义：8-10 强相关必推；5-7 相关；<5 不相关。\
严格按兴趣画像，融资/口水战/纯论文给低分。"""


def score_item(item) -> dict:
    user = f"标题：{item.title}\n来源：{item.source}\n正文：{item.raw_content[:1500]}"
    try:
        r = httpx.post(API,
            headers={"x-api-key": ANTHROPIC_API_KEY,
                     "anthropic-version": "2023-06-01",
                     "content-type": "application/json"},
            # max_tokens 给大：推理模型(deepseek)先吐 thinking 再吐答案，太小会截断
            json={"model": SCORE_MODEL, "max_tokens": 2000, "system": SYSTEM,
                  "messages": [{"role": "user", "content": user}]},
            timeout=60)  # 代理由环境变量 HTTP_PROXY/HTTPS_PROXY 自动生效
        # 取 type==text 的块（推理模型会先返回 thinking 块，需跳过）
        blocks = r.json().get("content", [])
        text = next((b["text"] for b in blocks if b.get("type") == "text"), "")
        return _parse_json(text)
    except Exception as ex:
        print(f"[scorer] failed for {item.url}: {ex}")
        return {"score": 0}


def _parse_json(text: str) -> dict:
    """容错解析：先直接 loads，失败则截取首个 {...} 再试。"""
    text = text.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise


def enrich(item):
    """把打分结果回填到 item，返回 item 本身。"""
    d = score_item(item)
    item.score = int(d.get("score", 0) or 0)
    item.reason = d.get("reason", "")
    item.summary = d.get("summary", "")
    item.push_title = d.get("push_title", item.title)
    item.tags = d.get("tags", []) or []
    return item


if __name__ == "__main__":
    from datetime import datetime

    from models import Item

    sample = Item(
        title="开源 Agent 框架 LangGraph 发布 1.0",
        url="https://example.com/langgraph",
        source="github_trending", published=datetime.now(),
        raw_content="一个用于构建有状态多步 Agent 的开源框架，支持图式编排……",
    )
    if not ANTHROPIC_API_KEY:
        print("未配置 ANTHROPIC_API_KEY，仅打印 SYSTEM 提示词：\n")
        print(SYSTEM)
    else:
        print("打分结果:", enrich(sample))
