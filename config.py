"""集中配置：密钥来自 .env，行为（平台/兴趣/调度）来自 radar_config.yaml。

兴趣画像与信源都在 yaml 里，随时可调（也可在网页 /edit 在线改）。
独立运行：python config.py —— 打印已加载的关键配置（脱敏）。
"""
import os
from pathlib import Path

import yaml

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# —— 密钥 / 凭据（来自 .env）——
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_BASE_URL = os.getenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/")
SCORE_MODEL = (os.getenv("SCORE_MODEL") or os.getenv("MODEL_ID")
               or "claude-haiku-4-5-20251001")
BARK_KEY = os.getenv("BARK_KEY", "")
BARK_HOST = os.getenv("BARK_HOST", "https://api.day.app")
FEISHU_APP_TOKEN = os.getenv("FEISHU_APP_TOKEN", "")
FEISHU_TABLE_ID = os.getenv("FEISHU_TABLE_ID", "")
FEISHU_APP_ID = os.getenv("FEISHU_APP_ID", "")
FEISHU_APP_SECRET = os.getenv("FEISHU_APP_SECRET", "")
DB_PATH = os.getenv("DB_PATH", "data/radar.db")
HTTP_PROXY = os.getenv("HTTP_PROXY", "")
CONFIG_PATH = os.getenv("RADAR_CONFIG", "radar_config.yaml")
CONFIG_EDIT_TOKEN = os.getenv("CONFIG_EDIT_TOKEN", "")   # 网页在线编辑口令

# —— 行为配置（来自 radar_config.yaml）——
DEFAULT_SOURCE_WEIGHT = 1


def load_config(path: str = CONFIG_PATH) -> dict:
    """读取 yaml 配置；文件缺失或解析失败则返回 {}（用内置默认）。"""
    p = Path(path)
    if not p.exists():
        return {}
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as ex:
        print(f"[config] yaml 解析失败，用默认: {ex}")
        return {}


CFG = load_config()
_sched = CFG.get("schedule", {})
DAILY_TIME = str(_sched.get("daily_time", "09:30"))
PUSH_INTERVAL_SECONDS = int(_sched.get("push_interval_seconds", 0))
PUSH_LIMIT = int(_sched.get("push_limit", 0))
SCORE_THRESHOLD = int(CFG.get("score_threshold", 7))

_intr = CFG.get("interests", {})
INTEREST_PROFILE = (f"关注：{_intr.get('like', '')}\n"
                    f"不关注：{_intr.get('dislike', '')}")

WEB_BG_VIDEO = (CFG.get("web", {}) or {}).get("background_video", "")
SOURCE_WEIGHTS = CFG.get("source_weights", {}) or {}
SOURCES = CFG.get("sources", {}) or {}
# 供 adapters/twitter.py 自测复用
NITTER_INSTANCES = (SOURCES.get("twitter", {}) or {}).get(
    "nitter_instances", ["nitter.net"])


def rank_score(item) -> float:
    """排序用加权分 = LLM 分 + 来源权重。外网/推特更靠前。"""
    w = SOURCE_WEIGHTS.get(item.source)
    if w is None and item.source.startswith("twitter"):
        w = SOURCE_WEIGHTS.get("twitter")
    return item.score + (DEFAULT_SOURCE_WEIGHT if w is None else w)


def _mask(s: str) -> str:
    return (s[:4] + "***") if s else "(未设置)"


if __name__ == "__main__":
    print("ANTHROPIC_API_KEY:", _mask(ANTHROPIC_API_KEY))
    print("ANTHROPIC_BASE_URL:", ANTHROPIC_BASE_URL, "| 模型:", SCORE_MODEL)
    print("BARK_KEY:", _mask(BARK_KEY))
    print(f"调度: 每天 {DAILY_TIME} | 间隔 {PUSH_INTERVAL_SECONDS}s | "
          f"上限 {PUSH_LIMIT} | 阈值 {SCORE_THRESHOLD}")
    print("加权:", SOURCE_WEIGHTS)
    print("平台:", list(SOURCES.keys()))
    print("INTEREST_PROFILE:\n", INTEREST_PROFILE)
