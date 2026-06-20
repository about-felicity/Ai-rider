FROM python:3.12-slim
WORKDIR /app

# Scrapling 的 Camoufox/Playwright 需要系统依赖（未用 Scrapling 可精简）
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget gnupg ca-certificates && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 若启用 Scrapling 浏览器 fetcher，取消下一行注释（命令以实际版本为准）
# RUN pip install scrapling && scrapling install

COPY . .
CMD ["python", "main.py"]
