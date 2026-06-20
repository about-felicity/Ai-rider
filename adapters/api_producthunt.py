"""Product Hunt adapter。

PH 官方 GraphQL 需要 token；无 token 时自动退化为官方 RSS（零配置可跑）。
独立运行：python adapters/api_producthunt.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime  # noqa: E402

import httpx  # noqa: E402

from adapters.base import BaseAdapter  # noqa: E402
from models import Item  # noqa: E402

RSS_FALLBACK = "https://www.producthunt.com/feed"
GRAPHQL = "https://api.producthunt.com/v2/api/graphql"
QUERY = """query { posts(order: VOTES, first: 20) { edges { node {
  name tagline url createdAt } } } }"""


class ProductHuntAdapter(BaseAdapter):
    source = "producthunt"

    def __init__(self, token: str = ""):
        self.token = token or os.getenv("PRODUCTHUNT_TOKEN", "")

    def fetch(self) -> list[Item]:
        try:
            if self.token:
                return self._fetch_api()
            return self._fetch_rss()
        except Exception as ex:
            print(f"[{self.source}] fetch failed: {ex}")
            return []

    def _fetch_api(self) -> list[Item]:
        r = httpx.post(GRAPHQL, json={"query": QUERY},
                       headers={"Authorization": f"Bearer {self.token}"},
                       timeout=20)
        edges = r.json()["data"]["posts"]["edges"]
        items = []
        for e in edges:
            n = e["node"]
            items.append(Item(
                title=n["name"], url=n["url"], source=self.source,
                published=self._iso(n.get("createdAt")),
                raw_content=n.get("tagline", ""),
            ))
        return items

    def _fetch_rss(self) -> list[Item]:
        import feedparser
        d = feedparser.parse(RSS_FALLBACK)
        items = []
        for e in d.entries[:25]:
            items.append(Item(
                title=e.get("title", ""), url=e.get("link", ""),
                source=self.source, published=datetime.utcnow(),
                raw_content=(e.get("summary", "") or "")[:1000],
            ))
        return items

    @staticmethod
    def _iso(s) -> datetime:
        try:
            return datetime.fromisoformat((s or "").replace("Z", "+00:00"))
        except ValueError:
            return datetime.utcnow()


if __name__ == "__main__":
    got = ProductHuntAdapter().fetch()
    print(f"抓到 {len(got)} 条，前 3 条：")
    for it in got[:3]:
        print(f"  - {it.title}: {it.raw_content}\n    {it.url}")
