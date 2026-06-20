"""Hacker News API adapter（官方 Firebase API，零反爬）。

约定：url=项目本身链接（外链）；raw_url=HN 讨论页，放进推送正文第二行。
独立运行：python adapters/api_hackernews.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime  # noqa: E402

import httpx  # noqa: E402

from adapters.base import BaseAdapter  # noqa: E402
from models import Item  # noqa: E402

API = "https://hacker-news.firebaseio.com/v0"
HN_ITEM = "https://news.ycombinator.com/item?id={id}"


class HackerNewsAdapter(BaseAdapter):
    source = "hackernews"

    def __init__(self, story_type: str = "topstories", limit: int = 30):
        # story_type: topstories / newstories / showstories
        self.story_type = story_type
        self.limit = limit

    def fetch(self) -> list[Item]:
        try:
            with httpx.Client(timeout=20) as cli:
                ids = cli.get(f"{API}/{self.story_type}.json").json()[:self.limit]
                items: list[Item] = []
                for sid in ids:
                    s = cli.get(f"{API}/item/{sid}.json").json() or {}
                    if not s.get("title"):
                        continue
                    discuss = HN_ITEM.format(id=sid)
                    items.append(Item(
                        title=s["title"],
                        url=s.get("url") or discuss,   # 无外链时主链接退化为讨论页
                        source=self.source,
                        published=datetime.fromtimestamp(s.get("time", 0)),
                        raw_content=s.get("text", "")[:1500],
                        raw_url=discuss,
                    ))
                return items
        except Exception as ex:
            print(f"[{self.source}] fetch failed: {ex}")
            return []


if __name__ == "__main__":
    got = HackerNewsAdapter("showstories", limit=10).fetch()
    print(f"抓到 {len(got)} 条，前 3 条：")
    for it in got[:3]:
        print(f"  - {it.title}\n    url={it.url}\n    讨论={it.raw_url}")
