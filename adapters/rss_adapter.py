"""通用 RSS Adapter（配置驱动，一份代码服务多源）。

新增一个 RSS 源只改 config.RSS_FEEDS，不动这里。
独立运行：python adapters/rss_adapter.py [feed_url] —— 抓一个源并打印前几条。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime  # noqa: E402

import feedparser  # noqa: E402

from adapters.base import BaseAdapter  # noqa: E402
from adapters.media import entry_image  # noqa: E402
from models import Item  # noqa: E402

MAX_ENTRIES = 40            # 每源最多取多少条
SUMMARY_LIMIT = 2000       # raw_content 截断长度
# 浏览器 UA：huggingface/openai/qbitai 等会拦截 feedparser 默认 UA，必须伪装
UA = "Mozilla/5.0 (compatible; ai-radar/1.0; +https://github.com/)"


class RSSAdapter(BaseAdapter):
    def __init__(self, source: str, feed_url: str):
        self.source = source
        self.feed_url = feed_url

    def fetch(self) -> list[Item]:
        try:
            d = feedparser.parse(self.feed_url, request_headers={"User-Agent": UA})
            items: list[Item] = []
            for e in d.entries[:MAX_ENTRIES]:
                items.append(Item(
                    title=e.get("title", ""),
                    url=e.get("link", ""),
                    source=self.source,
                    published=self._parse_time(e),
                    raw_content=(e.get("summary", "") or "")[:SUMMARY_LIMIT],
                    image=entry_image(e),
                ))
            return items
        except Exception as ex:  # 铁律：单源失败不拖垮主干
            print(f"[RSS:{self.source}] fetch failed: {ex}")
            return []

    @staticmethod
    def _parse_time(entry) -> datetime:
        for key in ("published_parsed", "updated_parsed"):
            t = entry.get(key)
            if t:
                return datetime(*t[:6])
        return datetime.utcnow()


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "https://hnrss.org/show"
    got = RSSAdapter("demo_rss", url).fetch()
    print(f"抓到 {len(got)} 条，前 3 条：")
    for it in got[:3]:
        print(f"  - [{it.published:%Y-%m-%d}] {it.title}\n    {it.url}")
