"""编排主干：adapters → dedup → score → 阈值过滤 → sinks。

主干统一，只认 Item；加新源不动这里。
独立运行：python core/pipeline.py —— 注册一个内置假 adapter 跑通全链路（dry-run）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time  # noqa: E402

from adapters.base import REGISTRY  # noqa: E402
from adapters.media import fill_missing_images  # noqa: E402
from config import (  # noqa: E402
    DB_PATH, PUSH_INTERVAL_SECONDS, PUSH_LIMIT, SCORE_THRESHOLD, rank_score,
)
from core.dedup import Dedup  # noqa: E402
from core.history import History  # noqa: E402
from core.scorer import enrich  # noqa: E402
from sinks import bark, feishu  # noqa: E402


def collect() -> list:
    """各源独立容错地采集，汇总成 raw 列表。"""
    raw = []
    for ad in REGISTRY:
        got = ad.fetch()
        print(f"  [{ad.source}] {len(got)} 条")
        raw.extend(got)
    return raw


def run_once(db_path: str = DB_PATH, deliver: bool = True) -> dict:
    """跑一轮完整链路。deliver=False 时只打分不推送（dry-run）。"""
    dedup = Dedup(db_path)
    hist = History(db_path)
    raw = collect()
    fresh = [it for it in raw if dedup.is_new(it)]
    scored = [enrich(it) for it in fresh]
    keep = sorted([it for it in scored if it.score >= SCORE_THRESHOLD],
                  key=rank_score, reverse=True)   # 外网/推特加权靠前
    if PUSH_LIMIT > 0:
        keep = keep[:PUSH_LIMIT]                  # 只推 Top N
    fill_missing_images(keep)                     # 给无图项补 og:image
    for i, it in enumerate(keep):
        if deliver:
            bark.push(it)
            feishu.archive(it)
            hist.add(it)
            # 逐条间隔推送（防刷屏/限流）；最后一条不再等待
            if PUSH_INTERVAL_SECONDS and i < len(keep) - 1:
                time.sleep(PUSH_INTERVAL_SECONDS)
        dedup.mark(it)
    # 未达阈值的也标记，避免下次重复打分浪费 token
    for it in fresh:
        dedup.mark(it)
    dedup.close()
    hist.close()
    stats = {"raw": len(raw), "fresh": len(fresh), "pushed": len(keep)}
    print(f"采集 {stats['raw']} / 去重后 {stats['fresh']} / 推送 {stats['pushed']}")
    return stats


if __name__ == "__main__":
    from datetime import datetime

    from adapters.base import BaseAdapter, clear_registry, register
    from models import Item

    class _DemoAdapter(BaseAdapter):
        source = "demo"

        def fetch(self) -> list[Item]:
            return [Item("演示资讯：新开源 Agent 框架", "https://example.com/x",
                         self.source, datetime.now(),
                         raw_content="一个值得 star 的开源 Agent 框架")]

    clear_registry()
    register(_DemoAdapter())
    print("dry-run（不真正推送）：")
    run_once(db_path=":memory:", deliver=False)
