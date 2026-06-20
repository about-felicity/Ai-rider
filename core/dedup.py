"""两层去重（SQLite 持久化）。

① URL 归一化精确去重（已推过的不再推）；
② 标题相似度去重（同一事件多源报道，只推一条，与近 3 天标题比对）。
独立运行：python core/dedup.py —— 用内存库自测 is_new / mark 行为。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sqlite3  # noqa: E402
from difflib import SequenceMatcher  # noqa: E402

SIMILARITY_THRESHOLD = 0.85   # 标题相似度阈值，超过判为重复


class Dedup:
    def __init__(self, db_path: str = "data/radar.db"):
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("""CREATE TABLE IF NOT EXISTS seen(
            key TEXT PRIMARY KEY, title TEXT, ts TEXT)""")
        self.conn.commit()

    def is_new(self, item) -> bool:
        key = item.dedup_key()
        if self.conn.execute("SELECT 1 FROM seen WHERE key=?", (key,)).fetchone():
            return False
        cur = self.conn.execute(
            "SELECT title FROM seen WHERE ts > datetime('now','-3 day')")
        for (t,) in cur.fetchall():
            if SequenceMatcher(None, t, item.title).ratio() > SIMILARITY_THRESHOLD:
                return False
        return True

    def mark(self, item) -> None:
        self.conn.execute(
            "INSERT OR IGNORE INTO seen VALUES(?,?,datetime('now'))",
            (item.dedup_key(), item.title))
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()


if __name__ == "__main__":
    from datetime import datetime

    from models import Item

    d = Dedup(":memory:")
    a = Item("Claude 新模型发布", "https://x.com/a?ref=1", "src", datetime.now())
    b = Item("Claude 新模型发布！", "https://x.com/b", "src2", datetime.now())
    print("a 首次 is_new:", d.is_new(a))      # True
    d.mark(a)
    print("a 再次 is_new:", d.is_new(a))      # False（URL 命中）
    print("b 近似标题 is_new:", d.is_new(b))  # False（标题相似）
    d.close()
