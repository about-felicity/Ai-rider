"""统一数据契约：Item。

整个系统的核心约定，主干只认 Item。所有 adapter 必须吐出 Item。
独立运行：python models.py —— 构造一条样例并打印去重键。
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Item:
    title: str                      # 原始标题（打分后由 push_title 覆盖展示）
    url: str                        # 【主跳转链接】标准 https，iOS 自动判断跳 App/浏览器
    source: str                     # 来源标识：github / hn / reddit / bilibili ...
    published: datetime             # 发布时间（统一 Asia/Shanghai 语义）
    raw_content: str = ""           # 供 LLM 打分/摘要的正文/描述（越全越准）
    raw_url: Optional[str] = None   # 备用/讨论链接（如 HN 讨论页），放进推送正文第二行
    image: str = ""                 # 配图 URL（有则网页卡片展示；adapter 尽量填）

    # —— 以下由 scorer 回填，adapter 不填 ——
    score: int = 0                  # LLM 相关性打分 0-10
    reason: str = ""                # 为什么值得看（一句）
    summary: str = ""               # 三句话摘要
    tags: list[str] = field(default_factory=list)
    push_title: str = ""            # LLM 生成的推送标题

    def dedup_key(self) -> str:
        """归一化 URL 作为去重主键：去掉 query 与结尾斜杠。"""
        return self.url.split("?")[0].rstrip("/")

    def display_title(self) -> str:
        """对外展示标题：优先 LLM 生成的 push_title。"""
        return self.push_title or self.title


if __name__ == "__main__":
    demo = Item(
        title="Anthropic 发布 Claude 新模型",
        url="https://www.anthropic.com/news/claude?utm=abc/",
        source="anthropic_news",
        published=datetime.now(),
        raw_content="正文示例……",
        raw_url="https://news.ycombinator.com/item?id=1",
    )
    print("Item:", demo)
    print("dedup_key:", demo.dedup_key())
    print("display_title:", demo.display_title())
