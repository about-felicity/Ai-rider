"""推送历史存档（SQLite）。记录每条已推送资讯，供网页看板展示。

与去重库可共用同一个 .db 文件（不同表）。
独立运行：python core/history.py —— 用内存库自测写入/读取。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sqlite3  # noqa: E402


class History:
    def __init__(self, db_path: str = "data/radar.db"):
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("""CREATE TABLE IF NOT EXISTS history(
            ts TEXT, source TEXT, score INT, title TEXT,
            summary TEXT, url TEXT, tags TEXT, image TEXT)""")
        self._migrate()
        self.conn.commit()

    def _migrate(self) -> None:
        """老库补 image 列（向后兼容）。"""
        cols = [r[1] for r in self.conn.execute("PRAGMA table_info(history)")]
        if "image" not in cols:
            self.conn.execute("ALTER TABLE history ADD COLUMN image TEXT")

    def add(self, item) -> None:
        self.conn.execute(
            "INSERT INTO history VALUES(datetime('now','localtime'),?,?,?,?,?,?,?)",
            (item.source, item.score, item.display_title(), item.summary,
             item.url, ",".join(item.tags), item.image))
        self.conn.commit()

    def recent(self, limit: int = 50) -> list[dict]:
        cur = self.conn.execute(
            "SELECT ts,source,score,title,summary,url,tags,image "
            "FROM history ORDER BY ts DESC LIMIT ?", (limit,))
        cols = ["ts", "source", "score", "title", "summary", "url", "tags", "image"]
        return [dict(zip(cols, row)) for row in cur.fetchall()]

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM history").fetchone()[0]

    def close(self) -> None:
        self.conn.close()


if __name__ == "__main__":
    from datetime import datetime

    from models import Item

    h = History(":memory:")
    it = Item("测试推送", "https://x.com/a", "twitter_openai", datetime.now(),
              score=9, summary="一条测试", tags=["Agent", "模型"])
    it.push_title = "测试标题"
    h.add(it)
    print("count:", h.count())
    print("recent:", h.recent())
    h.close()
