"""
飞书推送模块
支持：云文档（创建/更新）+ 群聊机器人卡片
"""

import os
import re
import requests
from datetime import datetime


class FeishuPublisher:
    """飞书推送器"""

    def __init__(self, config: dict):
        self.cloud_doc_enabled = config.get('cloud_doc', {}).get('enabled', False)
        self.bot_enabled = config.get('bot', {}).get('enabled', False)

        # 云文档配置
        doc_cfg = config.get('cloud_doc', {})
        self.doc_token = os.getenv('FEISHU_DOC_TOKEN', doc_cfg.get('token', ''))
        self.folder_token = os.getenv('FEISHU_FOLDER_TOKEN', doc_cfg.get('folder_token', ''))

        # 机器人配置
        bot_cfg = config.get('bot', {})
        self.webhook_url = os.getenv('FEISHU_WEBHOOK_URL', bot_cfg.get('webhook_url', ''))
        self.bot_name = bot_cfg.get('bot_name', 'AI 日报')
        self.mention_list = bot_cfg.get('mention_list', [])

        self._base_url = "https://open.feishu.cn/open-apis"

    # ---- 云文档 ----

    def _create_doc(self, title: str, content: str) -> str:
        """创建飞书云文档，返回文档链接"""
        # Step 1: 创建空白文档
        url = f"{self._base_url}/docx/v1/documents"
        headers = {"Authorization": f"Bearer {self._gettenant_access_token()}"}
        payload = {
            "title": title,
            "folder_token": self.folder_token or None,
        }
        resp = requests.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        doc_token = resp.json().get('data', {}).get('document', {}).get('document_id')
        if not doc_token:
            raise ValueError(f"创建云文档失败: {resp.text}")

        # Step 2: 写入内容（Markdown 格式）
        blocks = self._markdown_to_blocks(content)
        block_url = f"{self._base_url}/docx/v1/documents/{doc_token}/blocks"
        body = {"children": blocks, "index": -1}
        requests.post(block_url, headers=headers, json=body)

        return f"https://vcnw4423lc08.feishu.cn/docx/{doc_token}"

    def _gettenant_access_token(self) -> str:
        """获取 tenant access token（简化版，实际建议缓存）"""
        app_id = os.getenv('FEISHU_APP_ID', '')
        app_secret = os.getenv('FEISHU_APP_SECRET', '')
        url = f"{self._base_url}/auth/v3/tenant_access_token/internal"
        resp = requests.post(url, json={"app_id": app_id, "app_secret": app_secret})
        resp.raise_for_status()
        return resp.json().get('tenant_access_token', '')

    def _markdown_to_blocks(self, md: str) -> list:
        """将 Markdown 文本转为飞书块结构"""
        blocks = []
        for line in md.split('\n'):
            line = line.strip()
            if not line:
                continue
            # 标题
            if line.startswith('### '):
                blocks.append({"block_type": 5, "heading3": {"elements": [{"type": "text", "text": line[4:]}]}})
            elif line.startswith('## '):
                blocks.append({"block_type": 4, "heading2": {"elements": [{"type": "text", "text": line[3:]}]}})
            elif line.startswith('# '):
                blocks.append({"block_type": 3, "heading1": {"elements": [{"type": "text", "text": line[2:]}]}})
            # 列表
            elif line.startswith('- ') or line.startswith('* '):
                blocks.append({"block_type": 12, "bullet": {"elements": [{"type": "text", "text": line[2:]}]}})
            # 链接
            elif '](' in line:
                m = re.match(r'\[(.+?)\]\((.+?)\)', line)
                if m:
                    blocks.append({
                        "block_type": 2, "text": {
                            "elements": [{"type": "text", "text": m.group(1), "link": {"url": m.group(2)}}],
                            "style": {}
                        }
                    })
            else:
                # 普通文本
                blocks.append({
                    "block_type": 2, "text": {
                        "elements": [{"type": "text", "text": line}],
                        "style": {}
                    }
                })
        return blocks

    # ---- 群聊机器人 ----

    def _send_bot_message(self, title: str, summary: str, doc_url: str):
        """发送群聊卡片消息"""
        if not self.webhook_url:
            print("  ⚠️ 未配置飞书 Webhook，跳过机器人推送")
            return

        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": f"📰 {title}"},
                    "template": "blue"
                },
                "elements": [
                    {"tag": "markdown", "content": summary[:500]},
                    {"tag": "hr"},
                    {"tag": "action", "actions": [
                        {"tag": "button", "text": {"tag": "plain_text", "content": "📖 查看完整日报"},
                          "type": "primary", "url": doc_url}
                    ]}
                ]
            }
        }
        resp = requests.post(self.webhook_url, json=payload)
        resp.raise_for_status()

    # ---- 主入口 ----

    def publish(self, markdown_content: str, results: list,
                digest_name: str = "AI Daily Digest") -> dict:
        """执行飞书推送"""
        date_str = datetime.now().strftime('%Y年%m月%d日')
        title = f"{digest_name} {date_str}"

        outputs = {}

        # 云文档
        if self.cloud_doc_enabled:
            try:
                doc_url = self._create_doc(title, markdown_content)
                outputs['cloud_doc'] = doc_url
                print(f"  ✅ 飞书云文档: {doc_url}")
            except Exception as e:
                outputs['cloud_doc'] = f"失败: {e}"
                print(f"  ❌ 飞书云文档: {e}")

        # 机器人卡片
        if self.bot_enabled and self.webhook_url:
            try:
                # 生成摘要预览（取前 3 条）
                preview = '\n'.join([
                    f"• {r.original_title}: {r.summary[:50]}..."
                    for r in results[:3]
                ])
                doc_url = outputs.get('cloud_doc', '#')
                self._send_bot_message(title, preview, doc_url)
                outputs['bot'] = "发送成功"
                print(f"  ✅ 飞书机器人卡片已发送")
            except Exception as e:
                outputs['bot'] = f"失败: {e}"
                print(f"  ❌ 飞书机器人: {e}")

        return outputs
