"""AI 资讯雷达 · 网页看板 + 配置在线编辑（Flask）。

- GET  /       看板：当前配置概览 + 最近推送列表
- GET  /edit   在线编辑 radar_config.yaml（需口令 CONFIG_EDIT_TOKEN）
- POST /edit   保存（先校验 yaml 语法；改完重启 main.py 生效）
独立运行：python web/app.py  → 浏览器开 http://localhost:8000
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yaml  # noqa: E402
from flask import Flask, redirect, render_template, request, url_for  # noqa: E402

from config import (  # noqa: E402
    CONFIG_EDIT_TOKEN, CONFIG_PATH, DB_PATH, WEB_BG_VIDEO, load_config,
)
from core.history import History  # noqa: E402

app = Flask(__name__)


@app.context_processor
def _inject_bg():
    """所有模板都能用 {{ bg_video }} 拿到背景视频地址。"""
    return {"bg_video": WEB_BG_VIDEO}


@app.route("/")
def index():
    cfg = load_config()
    hist = History(DB_PATH)
    try:
        items, total = hist.recent(80), hist.count()
    finally:
        hist.close()
    return render_template("index.html", cfg=cfg, items=items, total=total)


@app.route("/edit", methods=["GET", "POST"])
def edit():
    msg, ok = "", False
    if request.method == "POST":
        msg, ok = _save(request.form.get("token", ""),
                        request.form.get("yaml", ""))
    text = (Path(CONFIG_PATH).read_text(encoding="utf-8")
            if Path(CONFIG_PATH).exists() else "")
    return render_template("edit.html", text=text, msg=msg, ok=ok,
                           locked=not CONFIG_EDIT_TOKEN)


def _save(token: str, text: str) -> tuple[str, bool]:
    """校验口令与 yaml 语法后写回配置文件。"""
    if not CONFIG_EDIT_TOKEN:
        return "服务器未设置 CONFIG_EDIT_TOKEN，已禁用在线编辑。", False
    if token != CONFIG_EDIT_TOKEN:
        return "口令错误，未保存。", False
    try:
        yaml.safe_load(text)                       # 语法校验，错的不写
    except yaml.YAMLError as ex:
        return f"YAML 语法错误，未保存：{ex}", False
    Path(CONFIG_PATH).write_text(text, encoding="utf-8")
    return "✅ 已保存。重启 main.py 后生效。", True


if __name__ == "__main__":
    port = int(os.getenv("WEB_PORT", "8000"))
    print(f"网页看板启动：http://localhost:{port}  (Ctrl+C 退出)")
    app.run(host="0.0.0.0", port=port)
