"""飞书多维表格（Bitable）最小封装。

文档假设你已有 FeishuBitable 基建；这里提供一份自包含实现，便于本项目直接跑。
若你已有现成封装，删掉本文件、改 sinks/feishu.py 的 import 即可。
独立运行：python feishu_bitable.py —— 配齐凭据则真写入一行测试记录。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import time  # noqa: E402

import httpx  # noqa: E402

BASE = "https://open.feishu.cn/open-apis"


class FeishuBitable:
    def __init__(self, app_token: str, table_id: str,
                 app_id: str = "", app_secret: str = ""):
        self.app_token = app_token
        self.table_id = table_id
        self.app_id = app_id or os.getenv("FEISHU_APP_ID", "")
        self.app_secret = app_secret or os.getenv("FEISHU_APP_SECRET", "")
        self._token = ""
        self._token_exp = 0.0

    def _tenant_token(self) -> str:
        if self._token and time.time() < self._token_exp - 60:
            return self._token
        r = httpx.post(f"{BASE}/auth/v3/tenant_access_token/internal",
                       json={"app_id": self.app_id,
                             "app_secret": self.app_secret}, timeout=15)
        data = r.json()
        if data.get("code") != 0:
            raise RuntimeError(f"获取 tenant_access_token 失败: {data}")
        self._token = data["tenant_access_token"]
        self._token_exp = time.time() + data.get("expire", 7200)
        return self._token

    def add_record(self, fields: dict) -> dict:
        url = (f"{BASE}/bitable/v1/apps/{self.app_token}"
               f"/tables/{self.table_id}/records")
        r = httpx.post(url,
                       headers={"Authorization": f"Bearer {self._tenant_token()}",
                                "Content-Type": "application/json"},
                       json={"fields": fields}, timeout=20)
        data = r.json()
        if data.get("code") != 0:
            raise RuntimeError(f"写入 Bitable 失败: {data}")
        return data


if __name__ == "__main__":
    app_token = os.getenv("FEISHU_APP_TOKEN", "")
    table_id = os.getenv("FEISHU_TABLE_ID", "")
    if not (app_token and table_id and os.getenv("FEISHU_APP_ID")):
        print("缺少飞书凭据（FEISHU_APP_TOKEN/TABLE_ID/APP_ID/APP_SECRET），跳过实测")
        sys.exit(0)
    bt = FeishuBitable(app_token, table_id)
    print("写入结果:", bt.add_record({"标题": "AI雷达自检记录"}))
