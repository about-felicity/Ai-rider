# 部署指南（CentOS + Docker）

AI 资讯雷达：每天定点采集 AI 资讯 → LLM 打分 → 推送 iPhone(Bark) + 网页看板。
本文档面向 **CentOS 7/8/Stream**，用 Docker 一键部署调度器 + 网页两个服务。

---

## 0. 准备

- 一台 CentOS 云服务器（1 核 1G 起步够用），有 root 或 sudo
- 已开机常驻（雷达是 7×24 服务）
- 一个 DeepSeek（或 Anthropic）API Key、一个 Bark Key

---

## 1. 安装 Docker（CentOS）

```bash
# 清掉可能冲突的旧版 / podman
sudo yum remove -y docker docker-common docker-engine podman runc 2>/dev/null

# 官方脚本安装 Docker CE（自带 compose 插件）
curl -fsSL https://get.docker.com | sh
sudo systemctl enable --now docker

# 验证
docker --version
docker compose version
```
> 若 `docker compose` 提示找不到：`sudo yum install -y docker-compose-plugin`

---

## 2. 拉取项目

```bash
cd ~
git clone https://github.com/about-felicity/Ai-rider.git
cd Ai-rider
```

---

## 3. 配置 `.env`（密钥 + 代理）

```bash
cp .env.example .env
vi .env
```

必填项：

| 变量 | 说明 |
|---|---|
| `ANTHROPIC_API_KEY` | DeepSeek/Anthropic 的 key |
| `ANTHROPIC_BASE_URL` | DeepSeek 填 `https://api.deepseek.com/anthropic`；官方留默认 |
| `MODEL_ID` | DeepSeek 填 `deepseek-v4-pro`；官方填 `claude-haiku-4-5-20251001` |
| `BARK_KEY` | Bark App 里的 key |
| `CONFIG_EDIT_TOKEN` | **改成自己的强口令**（网页在线编辑要用，公网必改） |

**代理（按服务器地区）——很关键：**

- **香港 / 海外服务器**：`HTTP_PROXY=` 和 `NO_PROXY=` 都留空（直连 huggingface/x/openai/deepseek 都通）
- **大陆服务器**：直连 huggingface/x/nitter 大概率不通。要么在服务器上挂个代理把地址填进 `HTTP_PROXY`，要么换香港机最省事。DeepSeek 是国内接口，`NO_PROXY=api.deepseek.com` 让它直连

---

## 4. 放行网页端口

```bash
# 服务器防火墙（firewalld）
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --reload
```
> 还要去**云厂商控制台的安全组**也放行 8000（两层都要开）

---

## 5. 启动

```bash
docker compose up -d            # 首次会构建镜像装依赖，几分钟
docker compose ps               # 两个服务都应为 Up
```

浏览器打开 **http://你的服务器IP:8000** 看看板。

调度器会在每天 `radar_config.yaml` 里的 `daily_time`（默认 09:30）自动跑。

---

## 6. 验证 / 手动触发

```bash
# 不等到定点，立刻手动跑一次（会真推手机）
docker compose exec ai-radar python main.py --once

# 不推手机、只测采集+打分
docker compose exec ai-radar python main.py --dry

# 看已注册的源
docker compose exec ai-radar python main.py --list
```

---

## 7. 日常运维

```bash
docker compose logs -f ai-radar      # 看调度器日志
docker compose logs -f ai-radar-web  # 看网页日志
docker compose restart               # 改完 .env 后重启
docker compose down                  # 停止
git pull && docker compose up -d --build   # 更新代码后重建
```

改配置（扒哪些平台 / 兴趣 / 时间）：直接编辑 `radar_config.yaml` 或在网页 `/edit`
改完 `docker compose restart ai-radar` 生效。

---

## 8. CentOS 常见坑

- **SELinux**：挂载卷已用 `:z` 标记（见 docker-compose.yml）。若仍 `Permission denied`，
  临时 `sudo setenforce 0`，或 `sudo chcon -Rt svirt_sandbox_file_t ./data`
- **端口不通**：firewalld 和云安全组**两层**都要放行 8000
- **拉取镜像慢**：可配置 Docker 国内镜像加速（`/etc/docker/daemon.json` 的 `registry-mirrors`）

---

## 9. 安全提醒

- `.env` 含真实密钥，**已被 .gitignore 忽略，切勿提交**
- 8000 端口公网开放 = 任何人可看你的看板。介意的话：安全组只放行你的 IP，
  或前面套 Nginx + Basic Auth
- `CONFIG_EDIT_TOKEN` 务必改强口令，否则别人能在网页改你配置
