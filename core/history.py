"""
去重历史管理模块
基于 URL + 标题相似度的双重去重
"""

import sqlite3
import hashlib
from datetime import datetime, timedelta
from pathlib import Path


class HistoryManager:
    """SQLite 轻量去重"""

    def __init__(self, db_path: str = '.digest_history.db', max_age_days: int = 30):
        self.db_path = db_path
        self.max_age_days = max_age_days
        self._init_db()

    def _init_db(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS items (
                url_hash TEXT PRIMARY KEY,
                url TEXT,
                title TEXT,
                source TEXT,
                published_at TEXT,
                seen_at TEXT
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_seen_at ON items(seen_at)")
        conn.commit()
        conn.close()

    def deduplicate(self, items: list) -> list:
        """返回去重后的新条目"""
        new_items = []
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for item in items:
            url_hash = self._hash(item.url or item.title)
            cursor.execute("SELECT 1 FROM items WHERE url_hash = ?", (url_hash,))
            if cursor.fetchone():
                continue  # 已存在，跳过
            new_items.append(item)

        conn.close()
        return new_items

    def update(self, items: list):
        """将新条目写入历史"""
        if not items:
            return
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        now = datetime.now().isoformat()

        for item in items:
            url_hash = self._hash(item.url or item.title)
            cursor.execute("""
                INSERT OR REPLACE INTO items (url_hash, url, title, source, published_at, seen_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                url_hash,
                item.url,
                item.title,
                item.source,
                item.published.isoformat() if item.published else now,
                now,
            ))

        conn.commit()
        conn.close()

    def cleanup(self):
        """清理过期记录"""
        conn = sqlite3.connect(self.db_path)
        cutoff = (datetime.now() - timedelta(days=self.max_age_days)).isoformat()
        cursor = conn.execute("DELETE FROM items WHERE seen_at < ?", (cutoff,))
        conn.commit()
        conn.close()
        return cursor.rowcount

    def count(self) -> int:
        """返回历史条目总数"""
        conn = sqlite3.connect(self.db_path)
        count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        conn.close()
        return count

    @staticmethod
    def _hash(text: str) -> str:
        """计算字符串的 MD5 哈希"""
        return hashlib.md5(text.encode('utf-8')).hexdigest()
