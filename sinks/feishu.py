"""存档 Sink：飞书 Bitable。

把每条 Item 作为一行写入，便于日后按 来源/tag/时间 检索。
字段：标题、摘要、来源、标签、评分、链接、推送时间。
独立运行：python sinks/feishu.py —— 配齐凭据则真写入一行测试记录。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import (  # noqa: E402
    FEISHU_APP_ID, FEISHU_APP_SECRET, FEISHU_APP_TOKEN, FEISHU_TABLE_ID,
)
from feishu_bitable import FeishuBitable  # noqa: E402

_bt: FeishuBitable | None = None


def _client() -> FeishuBitable | None:
    """惰性初始化 FeishuBitable；缺凭据时返回 None。"""
    global _bt
    if not (FEISHU_APP_TOKEN and FEISHU_TABLE_ID and FEISHU_APP_ID):
        return None
    if _bt is None:
        _bt = FeishuBitable(app_token=FEISHU_APP_TOKEN, table_id=FEISHU_TABLE_ID,
                            app_id=FEISHU_APP_ID, app_secret=FEISHU_APP_SECRET)
    return _bt


def archive(item) -> bool:
    """存档一条 Item，成功返回 True。失败仅记日志，不抛出。"""
    bt = _client()
    if bt is None:
        print("[feishu] 未配置飞书凭据，跳过存档")
        return False
    try:
        bt.add_record({
            "标题": item.display_title(),
            "摘要": item.summary,
            "来源": item.source,
            "标签": ",".join(item.tags),
            "评分": item.score,
            "链接": {"text": "打开", "link": item.url},
            "推送时间": item.published.isoformat(),
        })
        return True
    except Exception as ex:
        print(f"[feishu] archive failed: {ex}")
        return False


if __name__ == "__main__":
    from datetime import datetime

    from models import Item

    demo = Item(
        title="测试存档", url="https://www.anthropic.com",
        source="self_test", published=datetime.now(),
        summary="一条用于验证飞书写入的测试记录。", score=9,
        tags=["测试", "Agent"], push_title="存档自检",
    )
    print("存档结果:", archive(demo))
