"""
Markdown 渲染模块
将总结结果渲染为格式化的 Markdown 文档
"""

import os
from datetime import datetime
from typing import Optional


class MarkdownRenderer:
    """Markdown 报告渲染器"""

    def __init__(self, config: dict):
        self.config = config
        self.date_format = config.get('date_format', '%Y年%m月%d日')
        self.timezone = config.get('timezone', 'Asia/Shanghai')
        self.template = config.get('template', self._default_template())

    def render(self, results: list, date: Optional[str] = None,
               digest_name: str = 'daily-digest') -> str:
        """将总结结果渲染为 Markdown 字符串"""

        # 格式化日期
        if date:
            date_str = date
        else:
            date_str = datetime.now().strftime(self.date_format)

        # 按分类分组
        categories = {}
        for r in results:
            if r.category not in categories:
                categories[r.category] = []
            categories[r.category].append(r)

        # 生成条目列表
        items_md = self._render_items(results)

        # 填充模板
        template = self.template
        content = template.format(
            title=f"{digest_name} - {date_str}",
            date=date_str,
            source_count=len(results),
            items=items_md,
            time=datetime.now().strftime('%H:%M:%S'),
            digest_name=digest_name,
        )
        return content

    def _render_items(self, results: list) -> str:
        """将条目渲染为 Markdown 列表"""
        lines = []
        for i, r in enumerate(results, 1):
            status_icon = '✅' if r.success else '❌'
            # 链接：优先用原始 URL，没有则用标题
            if r.url:
                title_link = f"[{r.original_title}]({r.url})"
            else:
                title_link = r.original_title

            lines.append(f"### {status_icon} {title_link}")
            lines.append(f"**来源**: {r.source} · **分类**: {r.category}")
            lines.append(f"{r.summary}")
            lines.append("")  # 空行分隔
        return '\n'.join(lines)

    @staticmethod
    def _default_template() -> str:
        return """# {title}

📅 **{date} · {source_count} 条更新**

---

{items}

---
*由 AI Daily Digest 自动生成 · {time}*
"""
