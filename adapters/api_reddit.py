"""Reddit adapter（走原生 .rss，单次请求，稳）。

Reddit 的 .json 接口对数据中心 IP/非浏览器 UA 常返回 403，且连续两次请求会被
429 限流；其原生 .rss 实测稳定可用，标题/链接/摘要足够喂打分。故只走 RSS。
若你的部署 IP 能正常访问 .json（更丰富的 selftext），可另写一个 JSON 版 adapter。
独立运行：python adapters/api_reddit.py [subreddit] [listing]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime  # noqa: E402

import feedparser  # noqa: E402

from adapters.base import BaseAdapter  # noqa: E402
from models import Item  # noqa: E402

UA = "ai-radar/1.0 (news aggregator)"


class RedditAdapter(BaseAdapter):
    def __init__(self, subreddit: str = "LocalLLaMA",
                 listing: str = "hot", limit: int = 25):
        self.subreddit = subreddit
        self.listing = listing
        self.limit = limit
        self.source = f"reddit_{subreddit.lower()}"

    def fetch(self) -> list[Item]:
        url = f"https://www.reddit.com/r/{self.subreddit}/{self.listing}/.rss"
        try:
            d = feedparser.parse(url, request_headers={"User-Agent": UA})
            if d.get("status") == 429:
                print(f"[{self.source}] 被限流(429)，本轮跳过")
                return []
            items: list[Item] = []
            for e in d.entries[:self.limit]:
                link = e.get("link", "")
                items.append(Item(
                    title=e.get("title", ""), url=link, source=self.source,
                    published=self._parse_time(e),
                    raw_content=(e.get("summary", "") or "")[:1500],
                    raw_url=link,
                ))
            return items
        except Exception as ex:
            print(f"[{self.source}] fetch failed: {ex}")
            return []

    @staticmethod
    def _parse_time(entry) -> datetime:
        for key in ("published_parsed", "updated_parsed"):
            t = entry.get(key)
            if t:
                return datetime(*t[:6])
        return datetime.utcnow()


if __name__ == "__main__":
    sub = sys.argv[1] if len(sys.argv) > 1 else "LocalLLaMA"
    listing = sys.argv[2] if len(sys.argv) > 2 else "hot"
    got = RedditAdapter(sub, listing).fetch()
    print(f"r/{sub}/{listing} 抓到 {len(got)} 条，前 3 条：")
    for it in got[:3]:
        print(f"  - {it.title}\n    {it.url}")
