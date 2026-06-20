"""Hugging Face adapter（官方公开 API，零反爬）。

抓最近热门 models / datasets。按 likes/下载排序，挑近期高热条目。
独立运行：python adapters/api_huggingface.py [models|datasets]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime  # noqa: E402

import httpx  # noqa: E402

from adapters.base import BaseAdapter  # noqa: E402
from models import Item  # noqa: E402


class HuggingFaceAdapter(BaseAdapter):
    def __init__(self, kind: str = "models", sort: str = "createdAt",
                 limit: int = 30):
        # kind: models / datasets；sort: createdAt / likes / downloads
        self.kind = kind
        self.sort = sort
        self.limit = limit
        self.source = f"hf_{kind}"

    def fetch(self) -> list[Item]:
        url = f"https://huggingface.co/api/{self.kind}"
        params = {"sort": self.sort, "direction": -1, "limit": self.limit}
        try:
            r = httpx.get(url, params=params, timeout=20)
            items: list[Item] = []
            for d in r.json():
                rid = d.get("id") or d.get("modelId", "")
                if not rid:
                    continue
                items.append(Item(
                    title=rid,
                    url=f"https://huggingface.co/{rid}",
                    source=self.source,
                    published=self._parse_time(d.get("createdAt")),
                    raw_content=self._desc(d),
                    image=("https://cdn-thumbnails.huggingface.co/"
                           f"social-thumbnails/{self.kind}/{rid}.png"),
                ))
            return items
        except Exception as ex:
            print(f"[{self.source}] fetch failed: {ex}")
            return []

    @staticmethod
    def _desc(d: dict) -> str:
        tags = ",".join(d.get("tags", [])[:8])
        likes, dl = d.get("likes", 0), d.get("downloads", 0)
        return f"likes={likes} downloads={dl} tags={tags}"

    @staticmethod
    def _parse_time(s) -> datetime:
        if not s:
            return datetime.utcnow()
        try:
            return datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return datetime.utcnow()


if __name__ == "__main__":
    kind = sys.argv[1] if len(sys.argv) > 1 else "models"
    got = HuggingFaceAdapter(kind).fetch()
    print(f"HF {kind} 抓到 {len(got)} 条，前 3 条：")
    for it in got[:3]:
        print(f"  - {it.title}  ({it.raw_content})\n    {it.url}")
