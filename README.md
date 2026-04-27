# AI Daily Digest

> **AI 驱动的信息日报系统** — 自动抓取 RSS 源 → AI 总结（替代翻译）→ 多渠道推送

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## 核心特性

| 特性 | 说明 |
|------|------|
| 🤖 **AI 总结** | 接入 OpenAI / Gemini / DeepSeek / Anthropic，生成简洁中文摘要，替代生硬翻译 |
| 📡 **RSS 聚合** | 支持 RSS 2.0 / Atom，自动过滤 + 去重 |
| 🔍 **智能过滤** | 关键词过滤 + 信任源标记，高质量内容优先 |
| 📤 **多渠道推送** | 飞书云文档 / 群聊机器人 / 企业微信 / Telegram / Email |
| ⚙️ **配置即代码** | 全 YAML 配置，无需修改源码 |
| ⏰ **定时任务** | GitHub Actions 定时运行，完全托管 |
| 🧹 **自动去重** | SQLite 本地去重，支持 30 天历史清理 |

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/YOUR_USERNAME/ai-daily-digest.git
cd ai-daily-digest
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置

```bash
cp .env.example .env
# 编辑 .env 填入 API Key
```

主要配置在 `config/` 目录下：

```
config/
├── feeds.yaml      # RSS 源列表（按领域分组）
├── settings.yaml   # AI 模型、Prompt、渲染模板
└── publishers.yaml # 推送渠道开关 + Webhook 配置
```

### 4. 本地运行

```bash
# 默认抓取 1 天
python main.py

# 抓取近 3 天，仅生成文件（不推送）
python main.py --days 3 --dry-run

# 指定配置目录
python main.py --config ./my-config
```

### 5. 部署到 GitHub Actions

1. Fork 本项目
2. 在 `Settings → Secrets` 中添加环境变量：
   - `OPENAI_API_KEY`
   - `FEISHU_WEBHOOK_URL`（可选）
   - `FEISHU_APP_ID` / `FEISHU_APP_SECRET`（可选）
3. 开启 `Settings → Actions → Enable Actions`
4. 每天北京时间 9:00 自动运行

## 配置说明

### feeds.yaml - RSS 源配置

```yaml
feeds:
  - name: "我的科技博客"
    url: "https://example.com/rss.xml"
    category: "科技"
    trust: true  # 高信任源，跳过 AI 相关性检测
```

### settings.yaml - AI 配置

```yaml
ai:
  provider: "openai"   # openai | gemini | deepseek | anthropic
  openai:
    model: "gpt-4o-mini"
    api_key: "${OPENAI_API_KEY}"
```

### publishers.yaml - 推送渠道

```yaml
publishers:
  feishu:
    enabled: true
    cloud_doc:
      enabled: true
      folder_token: "${FEISHU_FOLDER_TOKEN}"
    bot:
      enabled: true
      webhook_url: "${FEISHU_WEBHOOK_URL}"
```

## 项目结构

```
ai-daily-digest/
├── config/                    # YAML 配置（不动源码）
│   ├── feeds.yaml
│   ├── settings.yaml
│   └── publishers.yaml
├── core/                      # 核心逻辑
│   ├── fetcher.py            # RSS 抓取
│   ├── summarizer.py         # AI 总结（多 Provider）
│   ├── filter.py             # 关键词过滤
│   ├── renderer.py           # Markdown 生成
│   └── history.py            # SQLite 去重
├── publishers/                 # 推送通道
│   ├── feishu.py
│   ├── wecom.py
│   ├── telegram.py
│   └── email_publisher.py
├── main.py                    # 入口
├── .env.example
├── requirements.txt
└── .github/workflows/daily.yml  # 定时任务
```

## 从 sports-science-daily 迁移

如果你已有 `sports-science-daily` 项目，可以将其 RSS 源配置直接迁移：

```yaml
# 将原来的 RSS URL 复制到 config/feeds.yaml
feeds:
  - name: "Jeff Nippard"
    url: "https://www.youtube.com/feeds/videos.xml?channel_id=UCnyZciwiD3D5DzYRJVRd38Q"
    category: "健身科普"
    trust: true
```

## 自定义 AI Prompt

在 `settings.yaml` 中修改 `summary_prompt`：

```yaml
ai:
  summary_prompt: |
    你是一位专业编辑。请为以下文章生成一段简洁摘要：
    - 2-4 句话，20-80 字
    - 涵盖核心发现