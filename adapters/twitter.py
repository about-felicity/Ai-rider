"""Twitter/X adapter（二期）：走 nitter 镜像 RSS，免费但不稳。

X 有登录墙+强反爬、无官方免费 RSS。本 adapter 走 nitter 公共镜像的
/{account}/rss，多实例按序轮询容错；把 nitter 链接改写回 x.com，
点推送可跳 Twitter/X App。nitter 实例随时可能挂，量产前用本文件自测核对。
独立运行：python adapters/twitter.py [account]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime  # noqa: E402
from urllib.parse import urlparse  # noqa: E402

import feedparser  # noqa: E402

from adapters.base import BaseAdapter  # noqa: E402
from adapters.media import entry_image, to_x_pic  # noqa: E402
from models import Item  # noqa: E402

UA = "Mozilla/5.0 (compatible; ai-radar/1.0)"


class TwitterAdapter(BaseAdapter):
    def __init__(self, account: str, instances: list[str],
                 limit: int = 20, skip_replies: bool = True):
        self.account = account.lstrip("@")
        self.instances = instances
        self.limit = limit
        self.skip_replies = skip_replies   # 过滤「R to @」回复，降噪
        self.source = f"twitter_{self.account.lower()}"

    def fetch(self) -> list[Item]:
        for host in self.instances:        # 逐个 nitter 实例试，谁先成功用谁
            items = self._try_host(host)
            if items:
                return items
        print(f"[{self.source}] 所有 nitter 实例均无数据")
        return []

    def _try_host(self, host: str) -> list[Item]:
        try:
            url = f"https://{host}/{self.account}/rss"
            d = feedparser.parse(url, request_headers={"User-Agent": UA})
            if d.get("status") in (403, 429, 502) or not d.entries:
                return []
            items: list[Item] = []
            for e in d.entries:                 # 先过滤回复，再取够 limit 条
                title = e.get("title", "")
                if self.skip_replies and title.startswith("R to "):
                    continue
                items.append(Item(
                    title=title, url=self._to_x(e.get("link", "")),
                    source=self.source, published=self._time(e),
                    raw_content=(e.get("summary", "") or "")[:1500],
                ))
                if len(items) >= self.limit:
                    break
            return items
        except Exception as ex:
            print(f"[{self.source}] {host} 失败: {ex}")
            return []

    @staticmethod
    def _to_x(link: str) -> str:
        # https://nitter.net/OpenAI/status/123#m -> https://x.com/OpenAI/status/123
        path = urlparse(link).path
        return f"https://x.com{path}" if path else link

    @staticmethod
    def _time(entry) -> datetime:
        t = entry.get("published_parsed") or entry.get("updated_parsed")
        return datetime(*t[:6]) if t else datetime.utcnow()


if __name__ == "__main__":
    from config import NITTER_INSTANCES

    acct = sys.argv[1] if len(sys.argv) > 1 else "OpenAI"
    got = TwitterAdapter(acct, NITTER_INSTANCES).fetch()
    print(f"@{acct} 抓到 {len(got)} 条（已过滤回复），前 3 条：")
    for it in got[:3]:
        print(f"  - {it.title[:60]}\n    {it.url}")
