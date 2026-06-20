"""从 feedparser entry 里尽力提取一张配图 URL。

依次尝试：media:thumbnail / media:content / enclosure / 正文首个 <img>。
独立运行：python adapters/media.py —— 用假 entry 自测各路径。
"""
import re

_IMG_RE = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.I)


def entry_image(entry) -> str:
    """返回配图 URL，找不到则空串。"""
    for key in ("media_thumbnail", "media_content"):
        v = entry.get(key)
        if isinstance(v, list) and v and v[0].get("url"):
            return v[0]["url"]
    for link in entry.get("links", []) or []:
        if link.get("type", "").startswith("image") and link.get("href"):
            return link["href"]
    # 扫正文 HTML 的首张 <img>：summary 与 content:encoded 都查
    htmls = [entry.get("summary", "") or ""]
    for c in entry.get("content", []) or []:
        htmls.append(c.get("value", "") or "")
    for html in htmls:
        m = _IMG_RE.search(html)
        if m:
            return m.group(1)
    return ""


_OG_RE = (r'<meta[^>]+(?:property|name)=["\']{p}["\'][^>]+content=["\']([^"\']+)',
          r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{p}')


def og_image(url: str, timeout: int = 8) -> str:
    """抓取页面 og:image / twitter:image（best-effort），失败返回空串。"""
    import re

    import httpx
    try:
        r = httpx.get(url, timeout=timeout, follow_redirects=True, trust_env=True,
                      headers={"User-Agent": "Mozilla/5.0 (ai-radar)"})
        for prop in ("og:image", "twitter:image"):
            for pat in _OG_RE:
                m = re.search(pat.format(p=re.escape(prop)), r.text, re.I)
                if m:
                    return m.group(1)
    except Exception:
        pass
    return ""


def fill_missing_images(items) -> None:
    """给最终入选、且还没图的条目补 og:image（跳过推特，其图来自 nitter）。"""
    for it in items:
        if not it.image and not it.source.startswith("twitter"):
            it.image = og_image(it.url)


def to_x_pic(url: str) -> str:
    """nitter 图片代理 URL 还原为 twitter 原图（pbs.twimg.com），更稳。"""
    if not url:
        return ""
    m = re.search(r"/pic/(?:orig/)?(.+)$", url)
    if m:
        from urllib.parse import unquote
        path = unquote(m.group(1))
        if path.startswith("media/") or path.startswith("media%2F"):
            return "https://pbs.twimg.com/" + path
    return url


if __name__ == "__main__":
    cases = [
        {"media_thumbnail": [{"url": "https://a/t.jpg"}]},
        {"links": [{"type": "image/jpeg", "href": "https://a/e.jpg"}]},
        {"summary": 'hi <img src="https://a/s.png"> bye'},
        {"summary": "no image here"},
    ]
    for c in cases:
        print(entry_image(c) or "(无)")
    print(to_x_pic("https://nitter.net/pic/media%2FabcXYZ.jpg"))
