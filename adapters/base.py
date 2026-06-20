"""BaseAdapter 抽象类 + 简单注册机制。

铁律：每个 adapter 的 fetch() 必须自己 try/except，失败返回 [] 并记日志，
不得让单个源的故障拖垮整条 pipeline。
独立运行：python adapters/base.py —— 用一个假 adapter 验证注册表。
"""
import os
import sys

# 允许 `python adapters/base.py` 直接运行（把项目根加入 import 路径）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from abc import ABC, abstractmethod  # noqa: E402

from models import Item  # noqa: E402


class BaseAdapter(ABC):
    source: str = "base"            # 子类必须覆盖：来源标识

    @abstractmethod
    def fetch(self) -> list[Item]:
        """拉取本源最新内容，转成统一 Item 列表。

        失败必须捕获异常返回 []，不得抛出到主干。
        """
        ...


# 简单注册表：main 里 import 各 adapter 后即可遍历
REGISTRY: list[BaseAdapter] = []


def register(adapter: BaseAdapter) -> BaseAdapter:
    """注册一个 adapter 实例，返回它本身（便于链式）。"""
    REGISTRY.append(adapter)
    return adapter


def clear_registry() -> None:
    """清空注册表（测试/重载用）。"""
    REGISTRY.clear()


if __name__ == "__main__":
    from datetime import datetime

    class _FakeAdapter(BaseAdapter):
        source = "fake"

        def fetch(self) -> list[Item]:
            return [Item(title="测试条目", url="https://example.com",
                         source=self.source, published=datetime.now())]

    clear_registry()
    register(_FakeAdapter())
    print("注册数量:", len(REGISTRY))
    for ad in REGISTRY:
        print(f"  source={ad.source} -> {ad.fetch()}")
