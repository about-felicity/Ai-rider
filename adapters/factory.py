"""根据 radar_config.yaml 的 sources 段构建并注册各 adapter。

加平台 = 改 yaml；本文件负责把 yaml 翻译成具体 adapter 实例。
独立运行：python adapters/factory.py —— 按当前 yaml 注册并列出所有源。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adapters.api_hackernews import HackerNewsAdapter  # noqa: E402
from adapters.api_huggingface import HuggingFaceAdapter  # noqa: E402
from adapters.api_producthunt import ProductHuntAdapter  # noqa: E402
from adapters.api_reddit import RedditAdapter  # noqa: E402
from adapters.base import REGISTRY, clear_registry, register  # noqa: E402
from adapters.rss_adapter import RSSAdapter  # noqa: E402
from adapters.twitter import TwitterAdapter  # noqa: E402
from config import SOURCES  # noqa: E402


def register_sources(sources: dict = SOURCES) -> None:
    """读 yaml sources 段，逐平台注册 adapter。删某段=不扒该平台。"""
    clear_registry()
    for feed in sources.get("rss", []) or []:
        register(RSSAdapter(feed["name"], feed["url"]))

    hn = sources.get("hackernews", {}) or {}
    if hn.get("enabled"):
        register(HackerNewsAdapter(hn.get("story_type", "showstories"),
                                   hn.get("limit", 30)))
    hf = sources.get("huggingface", {}) or {}
    if hf.get("enabled"):
        register(HuggingFaceAdapter(hf.get("kind", "models"),
                                    hf.get("sort", "trendingScore"),
                                    hf.get("limit", 30)))
    if (sources.get("producthunt", {}) or {}).get("enabled"):
        register(ProductHuntAdapter())

    for sub in (sources.get("reddit", {}) or {}).get("subreddits", []) or []:
        register(RedditAdapter(sub))

    tw = sources.get("twitter", {}) or {}
    insts = tw.get("nitter_instances", []) or []
    for acct in tw.get("accounts", []) or []:
        register(TwitterAdapter(acct, insts))


if __name__ == "__main__":
    register_sources()
    print(f"按当前 yaml 注册了 {len(REGISTRY)} 个源：")
    for ad in REGISTRY:
        print(f"  - {ad.source}")
