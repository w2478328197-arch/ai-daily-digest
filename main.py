#!/usr/bin/env python3
"""
AI Daily Digest - 主入口
RSS 聚合 + AI 总结 + 多渠道推送

用法：
    python main.py                    # 默认抓取 1 天
    python main.py --days 3           # 抓取近 3 天
    python main.py --config ./config  # 指定配置目录
    python main.py --dry-run         # 仅生成 Markdown，不推送
"""

import argparse
import os
import sys
import yaml
from datetime import datetime
from pathlib import Path

# 核心模块
from core.fetcher import FeedFetcher
from core.filter import ContentFilter
from core.summarizer import BatchSummarizer
from core.renderer import MarkdownRenderer
from core.history import HistoryManager

# 推送模块
from publishers.feishu import FeishuPublisher
from publishers.wecom import WeComPublisher
from publishers.telegram import TelegramPublisher
from publishers.email_publisher import EmailPublisher


def load_yaml(path: str) -> dict:
    """加载 YAML 配置文件，支持 ${ENV_VAR} 环境变量替换"""
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 替换环境变量占位符 ${VAR_NAME}
    import re
    def replacer(m):
        var_name = m.group(1)
        return os.getenv(var_name, m.group(0))
    content = re.sub(r'\$\{([^}]+)\}', replacer, content)

    return yaml.safe_load(content)


def load_config(config_dir: str = 'config') -> dict:
    """加载所有配置"""
    base = Path(config_dir)
    config = {}

    # feeds
    if (base / 'feeds.yaml').exists():
        feeds_cfg = load_yaml(str(base / 'feeds.yaml'))
        config['feeds'] = feeds_cfg.get('feeds', [])
        config['filters'] = feeds_cfg.get('filters', {})

    # settings
    if (base / 'settings.yaml').exists():
        settings = load_yaml(str(base / 'settings.yaml'))
        config['digest'] = settings.get('digest', {})
        config['ai'] = settings.get('ai', {})
        config['renderer'] = settings.get('renderer', {})

    # publishers
    if (base / 'publishers.yaml').exists():
        publishers = load_yaml(str(base / 'publishers.yaml'))
        config['publishers'] = publishers.get('publishers', {})

    return config


def main():
    parser = argparse.ArgumentParser(description='AI Daily Digest - RSS + AI总结 + 多渠道推送')
    parser.add_argument('--days', type=int, default=1,
                        help='向前追溯天数（默认 1 天）')
    parser.add_argument('--config', type=str, default='config',
                        help='配置目录（默认 ./config）')
    parser.add_argument('--dry-run', action='store_true',
                        help='仅生成 Markdown，不推送')
    parser.add_argument('--digest-name', type=str, default='AI Daily Digest',
                        help='日报名称')
    parser.add_argument('--output', type=str, default='./output',
                        help='本地文件输出目录（默认 ./output）')

    args = parser.parse_args()

    # 加载配置
    config = load_config(args.config)

    # 解析 digest 配置
    digest_cfg = config.get('digest', {})
    digest_name = args.digest_name or digest_cfg.get('name', 'AI Daily Digest')
    lookback_days = args.days or digest_cfg.get('lookback_days', 1)

    print(f"\n{'='*50}")
    print(f"🚀 {digest_name} 启动 (lookback: {lookback_days} 天)")
    print(f"{'='*50}\n")

    # ---- 1. 历史管理 & 去重 ----
    history = HistoryManager('.digest_history.db')
    print(f"📚 历史记录: {history.count()} 条")

    # ---- 2. RSS 抓取 ----
    print(f"📡 抓取 RSS 源 ({len(config.get('feeds', []))} 个)...")
    fetcher = FeedFetcher(config['feeds'], lookback_days=lookback_days)
    all_items = fetcher.fetch_all()
    print(f"  → 原始条目: {len(all_items)} 条\n")

    # ---- 3. 内容过滤 ----
    print(f"🔍 内容过滤...")
    feed_filters = config.get('filters', {})
    content_filter = ContentFilter(feed_filters)
    filtered_items = content_filter.filter(all_items)
    print(f"  → 过滤后: {len(filtered_items)} 条\n")

    # ---- 4. 去重 ----
    new_items = history.deduplicate(filtered_items)
    print(f"🆕 去重后新增: {len(new_items)} 条")

    if not new_items:
        print("\n📭 今日无新内容，退出")
        sys.exit(0)

    # ---- 5. AI 总结 ----
    print(f"\n🤖 AI 总结中 ({len(new_items)} 条)...")
    ai_config = config.get('ai', {})
    summarizer = BatchSummarizer(ai_config)
    results = summarizer.batch_summarize(new_items)

    # ---- 6. 渲染 Markdown ----
    print(f"\n📝 生成报告...")
    renderer_config = config.get('renderer', {})
    renderer = MarkdownRenderer(renderer_config)
    date_str = datetime.now().strftime('%Y-%m-%d')
    markdown_content = renderer.render(
        results,
        date=date_str,
        digest_name=digest_name,
    )

    # 保存本地文件
    os.makedirs(args.output, exist_ok=True)
    output_path = os.path.join(
        args.output,
        f"{date_str}_{digest_name.replace(' ', '_')}.md"
    )
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    print(f"  ✅ 已保存: {output_path}")

    # ---- 7. 推送 ----
    if args.dry_run:
        print(f"\n🔕 Dry-run 模式，跳过推送")
        return

    print(f"\n📤 推送中...")
    publishers_cfg = config.get('publishers', {})

    # 飞书
    if publishers_cfg.get('feishu', {}).get('enabled'):
        try:
            feishu = FeishuPublisher(publishers_cfg['feishu'])
            result = feishu.publish(markdown_content, results, digest_name=digest_name)
            for k, v in result.items():
                print(f"  ✅ 飞书 [{k}]: {v}")
        except Exception as e:
            print(f"  ❌ 飞书推送失败: {e}")

    # 企业微信
    if publishers_cfg.get('wecom', {}).get('enabled'):
        try:
            wecom = WeComPublisher(publishers_cfg['wecom'])
            result = wecom.publish(markdown_content, results, digest_name=digest_name)
            print(f"  ✅ 企业微信: {result}")
        except Exception as e:
            print(f"  ❌ 企业微信失败: {e}")

    # Telegram
    if publishers_cfg.get('telegram', {}).get('enabled'):
        try:
            tg = TelegramPublisher(publishers_cfg['telegram'])
            result = tg.publish(markdown_content, results, digest_name=digest_name)
            print(f"  ✅ Telegram: {result}")
        except Exception as e:
            print(f"  ❌ Telegram 失败: {e}")

    # Email
    if publishers_cfg.get('email', {}).get('enabled'):
        try:
            email = EmailPublisher(publishers_cfg['email'])
            result = email.publish(markdown_content, results, digest_name=digest_name)
            print(f"  ✅ Email: {result}")
        except Exception as e:
            print(f"  ❌ Email 失败: {e}")

    # ---- 8. 更新历史 ----
    history.update(new_items)
    history.cleanup()  # 清理 30 天前记录

    success_count = sum(1 for r in results if r.success)
    print(f"\n{'='*50}")
    print(f"✅ 完成！总结 {success_count}/{len(results)} 条，已推送")
    print(f"{'='*50}\n")


if __name__ == '__main__':
    main()
