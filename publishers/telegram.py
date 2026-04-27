"""
Telegram 机器人推送模块
"""

import os
import requests


class TelegramPublisher:
    """Telegram Bot 推送"""

    def __init__(self, config: dict):
        self.bot_token = os.getenv('TELEGRAM_BOT_TOKEN', config.get('bot_token', ''))
        self.chat_id = os.getenv('TELEGRAM_CHAT_ID', config.get('chat_id', ''))
        self.enabled = config.get('enabled', False)

    def publish(self, markdown_content: str, results: list,
                digest_name: str = "AI Daily Digest") -> dict:
        """发送 Telegram 消息"""
        if not self.enabled:
            return {'status': 'disabled'}

        if not self.bot_token or not self.chat_id:
            return {'status': 'no_token_configured'}

        # 生成消息文本
        lines = [f"📰 **{digest_name}**\n"]
        for r in results[:10]:
            lines.append(f"\n👉 *{r.original_title}*")
            lines.append(f"{r.summary[:100]}")

        text = '\n'.join(lines)

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }

        resp = requests.post(url, json=payload)
        resp.raise_for_status()
        return {'status': 'success'}
