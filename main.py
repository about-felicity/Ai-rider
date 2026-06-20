"""入口：注册信源（按 yaml）+ 调度 + 主干编排。

用法：
  python main.py --once     手动跑一次完整链路（调试用）
  python main.py --dry      跑一次但不真正推送/存档（只采集+打分+去重）
  python main.py --list     列出已注册的信源
  python main.py            启动 APScheduler，每天定点常驻执行（时间见 yaml）
"""
import sys

from adapters.base import REGISTRY
from adapters.factory import register_sources
from config import DAILY_TIME, DB_PATH, PUSH_INTERVAL_SECONDS, PUSH_LIMIT
from core.pipeline import run_once


def _list_sources() -> None:
    print(f"已注册 {len(REGISTRY)} 个信源：")
    for ad in REGISTRY:
        print(f"  - {ad.source}")


def _start_scheduler() -> None:
    from apscheduler.schedulers.blocking import BlockingScheduler

    hour, minute = (DAILY_TIME.split(":") + ["0"])[:2]
    sched = BlockingScheduler(timezone="Asia/Shanghai")
    sched.add_job(run_once, "cron", hour=int(hour), minute=int(minute))
    gap = PUSH_INTERVAL_SECONDS
    limit = PUSH_LIMIT or "不限"
    print(f"AI 资讯雷达已启动：每天 {DAILY_TIME} 采集，"
          f"逐条间隔 {gap}s 推送，每轮最多 {limit} 条。等待调度…")
    sched.start()


def main() -> None:
    register_sources()
    if "--list" in sys.argv:
        _list_sources()
    elif "--dry" in sys.argv:
        run_once(db_path=DB_PATH, deliver=False)
    elif "--once" in sys.argv:
        run_once(db_path=DB_PATH, deliver=True)
    else:
        _start_scheduler()


if __name__ == "__main__":
    main()
