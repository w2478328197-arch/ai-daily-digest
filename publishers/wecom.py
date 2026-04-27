"""
企业微信机器人推送模块
"""

import os
import requests


class WeComPublisher:
    """企业微信机器人推送"""

    def __init__(self, config: dict):
        self.webhook_url = os.getenv('WECOM_WEBHOOK_URL', config.get('webhook_url', ''))
        self.enabled = config.get('enabled', False)

    def publish(self, markdown_content: str, results: list,
                digest_name: str = "AI Daily Digest") -> dict:
        """发送企业微信机器人消息"""
        if not self.enabled:
            return {'status': 'disabled'}

        if not self.webhook_url:
            return {'status': 'no_webhook_configured'}

        # 生成预览摘要
        preview_lines = [f"**{digest_name}**\n"]
        for r in results[:5]:
            preview_lines.append(f"• **{r.original_title}**\n  {r.summary[:60]}...")

        preview = '\n'.join(preview_lines)

        payload = {
            "msgtype": "markdown",
            "markdown": {
                "content": preview
            }
        }

        resp = requests.post(self.webhook_url, json=payload)
        resp.raise_for_status()
        return {'status': 'success'}
