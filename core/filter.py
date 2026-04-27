"""
内容过滤模块
基于关键词 + 信任等级的混合过滤
"""

import re
from dataclasses import dataclass


@dataclass
class FilterConfig:
    include_keywords: list[str]
    exclude_keywords: list[str]
    trust_keywords: list[str]   # 信任源额外豁免的关键词


class ContentFilter:
    """内容过滤器：判断条目是否值得处理"""

    def __init__(self, config: dict):
        # 解析 include 关键词
        self.include_keywords = config.get('include', [])
        self.exclude_keywords = config.get('exclude', [])
        self.trust_keywords = []  # 可扩展

        # 编译正则（大小写不敏感）
        self._include_re = self._compile_keywords(self.include_keywords)
        self._exclude_re = self._compile_keywords(self.exclude_keywords)

    def filter(self, items: list) -> list:
        """返回过滤后的条目列表"""
        passed = []
        for item in items:
            if self._passes_filter(item):
                passed.append(item)
        return passed

    def _passes_filter(self, item) -> bool:
        """判断单个条目是否通过过滤"""
        text = f"{item.title} {item.content}".lower()

        # 信任源直接通过（降低过滤门槛）
        if item.trust:
            return True

        # 必须命中 include 关键词
        if self.include_keywords:
            if not self._include_re.search(text):
                return False

        # 不能命中 exclude 关键词
        if self.exclude_keywords:
            if self._exclude_re.search(text):
                return False

        return True

    @staticmethod
    def _compile_keywords(keywords: list[str]) -> re.Pattern:
        """将关键词列表编译为一个正则表达式"""
        escaped = [re.escape(k) for k in keywords]
        pattern = '|'.join(escaped) if escaped else '(?!.)'
        return re.compile(pattern, re.IGNORECASE)
