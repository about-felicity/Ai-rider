"""Scrapling 范例 adapter：仅用于「无 RSS、有反爬」的网页列表页。

边界：Scrapling 解决 HTML 抓取 + 抗反爬 + 选择器不易碎，不能替代签名逆向
（B站/微博的数据在签名 API 里，不在页面 HTML 里）。有 RSS/API 的源不该上这里。
独立运行：python adapters/scrapling_generic.py（未装 scrapling 会给出提示）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime  # noqa: E402
from urllib.parse import urljoin  # noqa: E402

from adapters.base import BaseAdapter  # noqa: E402
from models import Item  # noqa: E402


class ScraplingListAdapter(BaseAdapter):
    """抓取一个列表页，按配置化选择器提取标题 + 链接。"""

    def __init__(self, source, list_url, item_selector, title_selector,
                 link_selector, stealth=False, limit=30):
        self.source = source
        self.list_url = list_url
        self.item_sel = item_selector
        self.title_sel = title_selector
        self.link_sel = link_selector
        self.stealth = stealth   # True → 用隐身浏览器 fetcher 抗 Cloudflare
        self.limit = limit

    def fetch(self) -> list[Item]:
        try:
            fetcher = self._pick_fetcher()
            page = fetcher.fetch(self.list_url)
            items: list[Item] = []
            for node in page.css(self.item_sel)[:self.limit]:
                title_node = node.css_first(self.title_sel)
                link_node = node.css_first(self.link_sel)
                if not title_node or not link_node:
                    continue
                link = link_node.attrib.get("href", "")
                if not link.startswith("http"):
                    link = urljoin(self.list_url, link)
                items.append(Item(title=title_node.text.strip(), url=link,
                                  source=self.source, published=datetime.utcnow()))
            return items
        except Exception as ex:
            print(f"[Scrapling:{self.source}] fetch failed: {ex}")
            return []

    def _pick_fetcher(self):
        # 延迟导入：未装 scrapling 时不影响其它 adapter
        from scrapling.fetchers import Fetcher, StealthyFetcher
        return StealthyFetcher if self.stealth else Fetcher


if __name__ == "__main__":
    demo = ScraplingListAdapter(
        source="demo_site",
        list_url="https://news.ycombinator.com/",
        item_selector="tr.athing",
        title_selector="span.titleline a",
        link_selector="span.titleline a",
    )
    got = demo.fetch()
    print(f"抓到 {len(got)} 条（若为 0 且报 ImportError，请先 pip install scrapling）")
    for it in got[:3]:
        print(f"  - {it.title}\n    {it.url}")
