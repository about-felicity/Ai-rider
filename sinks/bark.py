"""推送 Sink：Bark（iOS 服务端推送，原生支持可点击 URL 跳转）。

主链接统一推标准 https，iOS 自动判断：装了 App 走 Universal Link 跳 App，
没装 fallback 到 Safari。不要用 app:// scheme。
独立运行：python sinks/bark.py —— 有 BARK_KEY 则真推一条测试通知。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from urllib.parse import quote  # noqa: E402

import httpx  # noqa: E402

from config import BARK_HOST, BARK_KEY  # noqa: E402

GROUP = "AI雷达"


def push(item) -> bool:
    """推送一条 Item，成功返回 True。失败仅记日志，不抛出。"""
    if not BARK_KEY:
        print("[bark] 未配置 BARK_KEY，跳过推送")
        return False
    # safe="" 关键：标题/正文里的 '/' 必须转义，否则会拆出多余路径段导致 404
    title = quote(item.display_title(), safe="")
    body_lines = [item.summary or item.title, f"来源: {item.source}"]
    if item.raw_url:
        body_lines.append(f"讨论: {item.raw_url}")
    body = quote("\n".join(body_lines), safe="")
    params = {
        "url": item.url,            # 点击跳转：iOS 自动判断跳 App/浏览器
        "group": GROUP,             # 通知分组
        "level": "timeSensitive",   # 时效性通知，锁屏更显眼
    }
    try:
        r = httpx.get(f"{BARK_HOST}/{BARK_KEY}/{title}/{body}",
                      params=params, timeout=15)
        ok = r.status_code == 200
        if not ok:
            print(f"[bark] push non-200: {r.status_code} {r.text[:120]}")
        return ok
    except Exception as ex:
        print(f"[bark] push failed: {ex}")
        return False


if __name__ == "__main__":
    from datetime import datetime

    from models import Item

    demo = Item(
        title="测试推送", url="https://www.anthropic.com",
        source="self_test", published=datetime.now(),
        summary="这是一条 AI 雷达自检推送，点击应跳转 anthropic.com。",
        push_title="AI雷达自检",
    )
    print("推送结果:", push(demo))
