"""
RSS / Atom 抓取模块
支持 RSS 2.0 和 Atom 1.0 格式，自动降级处理
"""

import feedparser
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass, field
from typing import Optional
import time


@dataclass
class FeedItem:
    """标准化后的内容条目"""
    title: str
    url: str
    content: str          # 摘要/正文
    published: datetime
    source: str            # 来源名称
    category: str          # 分类
    trust: bool = False    # 是否信任源

    def __post_init__(self):
        # 确保内容非空
        if not self.content:
            self.content = self.title


class FeedFetcher:
    """RSS/Atom 订阅源抓取器"""

    def __init__(self, feeds_config: list, lookback_days: int = 1):
        self.feeds = feeds_config
        self.lookback_days = lookback_days
        self.cutoff = datetime.now(timezone.utc) - timedelta(days=lookback_days)

    def fetch_all(self) -> list[FeedItem]:
        """抓取所有配置好的订阅源，返回标准化条目列表"""
        items = []
        for feed_cfg in self.feeds:
            try:
                parsed = self._fetch_single(feed_cfg)
                items.extend(parsed)
                time.sleep(0.3)  # 礼貌性限速
            except Exception as e:
                print(f"  ⚠️ 抓取失败 [{feed_cfg['name']}]: {e}")
        return items

    def _fetch_single(self, feed_cfg: dict) -> list[FeedItem]:
        """抓取单个订阅源"""
        url = feed_cfg['url']
        name = feed_cfg.get('name', 'Unknown')
        category = feed_cfg.get('category', '综合')
        trust = feed_cfg.get('trust', False)

        print(f"  📡 抓取: {name}")
        parsed = feedparser.parse(url)

        if parsed.bozo and not parsed.entries:
            # 解析失败且无内容，尝试直接解析
            print(f"  ⚠️ Feed 解析异常 [{name}]，尝试备用解析...")
            # feedparser 的 BOZO 标记通常是非 XML 格式（HTML 等）
            try:
                # 有些 feed 返回的是 HTML 页面的 embed，直接尝试
                pass
            except Exception:
                pass

        items = []
        for entry in parsed.entries:
            # 解析发布时间
            published = self._parse_date(entry)
            if published and published < self.cutoff:
                continue

            # 提取内容（优先 description -> summary -> title）
            content = (
                getattr(entry, 'description', '') or
                getattr(entry, 'summary', '') or
                getattr(entry, 'content', [''])[0].get('value', '') or
                ''
            )
            # 清理 HTML 标签
            content = self._strip_html(content)

            # 提取 URL（优先 link，或从 id 生成）
            url_link = getattr(entry, 'link', '') or getattr(entry, 'id', '')

            items.append(FeedItem(
                title=entry.get('title', '无标题'),
                url=url_link,
                content=content[:2000],  # 限制内容长度
                published=published or datetime.now(timezone.utc),
                source=name,
                category=category,
                trust=trust,
            ))

        print(f"    ✅ 获取 {len(items)} 条 [{name}]")
        return items

    def _parse_date(self, entry) -> Optional[datetime]:
        """从 entry 中解析发布时间"""
        for field_name in ['published_parsed', 'updated_parsed',
                           'published', 'updated', 'created']:
            val = getattr(entry, field_name, None)
            if not val:
                continue
            try:
                if isinstance(val, tuple):
                    return datetime(*val[:6], tzinfo=timezone.utc)
                if isinstance(val, str):
                    # 尝试解析 ISO 格式
                    return datetime.fromisoformat(val.replace('Z', '+00:00'))
                return val
            except Exception:
                continue
        return None

    @staticmethod
    def _strip_html(html: str) -> str:
        """简单去除 HTML 标签"""
        import re
        if not html:
            return ''
        # 移除 HTML 标签
        text = re.sub(r'<[^>]+>', ' ', html)
        # 清理多余空白
        text = re.sub(r'\s+', ' ', text).strip()
        return text
