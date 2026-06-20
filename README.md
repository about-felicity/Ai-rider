# AI 资讯雷达

全网采集 AI 工具 / Agent / 工作流 / 模型资讯，经 LLM 相关性打分与摘要后，
定时推送到 iPhone（Bark）并存档到飞书 Bitable 的服务端机器人。

插件式架构：中间（去重→打分→摘要）和后端（推送→存档）是统一主干；
每个信源是一个独立 adapter，加新源 = 加一个文件，不动主干。

## 快速开始

```bash
cp .env.example .env          # 填密钥：ANTHROPIC_API_KEY / BARK_KEY / 飞书 / 代理
pip install -r requirements.txt
python main.py --list         # 看已注册信源
python main.py --dry          # 跑一次，只采集+打分+去重，不推送（调试）
python main.py --once         # 跑一次完整链路（真推送+存档）
python main.py                # 启动调度，每天定点常驻（时间见 yaml）
python web/app.py             # 启动网页看板  http://localhost:8000
```

Docker：`docker compose up -d`（起两个服务：调度器 + 网页；data/ 挂卷持久化）。

## 两层配置：密钥 vs 行为

- **`.env`** —— 只放密钥（API key、Bark、飞书、代理、网页编辑口令）。
- **`radar_config.yaml`** —— 放行为：**扒哪些平台、要哪种资讯（兴趣画像）、
  几点推、间隔多久、每轮几条、打分阈值、来源加权**。改它即可，无需动代码；
  也可在网页 `/edit` 在线改（需 `.env` 的 `CONFIG_EDIT_TOKEN` 口令）。

当前调度：每天 `schedule.daily_time` 采集一次 → 选出加权 Top `push_limit` 条 →
每隔 `push_interval_seconds` 秒推一条（防刷屏/限流）。

## 网页看板

```bash
python web/app.py             # 本地；服务器上用 docker compose 自动起
```
- `/`     看板：配置概览（平台/兴趣/调度）+ 最近推送列表（标题/评分/链接/时间）
- `/edit` 在线编辑 `radar_config.yaml`（口令校验 + yaml 语法校验，错的不写入）

## 每个模块都能独立运行（方便调试）

每个文件都内置 `__main__` 自测，可单独执行：

| 命令 | 验证内容 |
|---|---|
| `python models.py` | Item 数据契约 / 去重键 |
| `python config.py` | 配置加载（脱敏打印） |
| `python adapters/base.py` | 注册表机制 |
| `python adapters/rss_adapter.py [url]` | 抓一个 RSS 源 |
| `python adapters/api_hackernews.py` | HN API |
| `python adapters/api_reddit.py [sub]` | Reddit |
| `python adapters/api_huggingface.py [models\|datasets]` | HF API |
| `python adapters/api_producthunt.py` | Product Hunt（无 token 退化 RSS） |
| `python adapters/scrapling_generic.py` | Scrapling 范例 |
| `python core/dedup.py` | 两层去重逻辑 |
| `python core/scorer.py` | LLM 打分（无 key 时打印 prompt） |
| `python core/pipeline.py` | 主干全链路 dry-run |
| `python sinks/bark.py` | Bark 推送自检 |
| `python sinks/feishu.py` | 飞书存档自检 |

> Windows PowerShell 用 `;` 连接命令；上表用 `\|` 表示「或」。

## 加新源 SOP

1. 复制 `adapters/_template.py` → `adapters/xxx.py`，实现 `fetch()` 转 `Item`。
2. `fetch()` 内整体 try/except，失败返回 `[]` 并打日志（铁律）。
3. 在 `main.py` 的 `register_sources()` 里 `register(XxxAdapter(...))`。
4. `python main.py --once` 验证产出 / 打分 / 推送跳转。

## 约束

- 每个文件 < 200 行，单一职责，独立可跑。
- 单源故障隔离：任一 adapter 异常都不影响其余源与整批推送。
- RSS URL 为占位示意，部署时必须逐个 `curl` 验证可用性。
