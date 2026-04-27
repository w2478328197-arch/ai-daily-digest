"""
Email 推送模块
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime


class EmailPublisher:
    """Email 推送"""

    def __init__(self, config: dict):
        self.smtp_host = config.get('smtp_host', 'smtp.gmail.com')
        self.smtp_port = config.get('smtp_port', 587)
        self.smtp_user = os.getenv('EMAIL_USER', config.get('smtp_user', ''))
        self.smtp_password = os.getenv('EMAIL_PASSWORD', config.get('smtp_password', ''))
        self.from_addr = os.getenv('EMAIL_FROM', config.get('from_addr', self.smtp_user))
        self.to_addrs = [os.getenv('EMAIL_TO', a) for a in config.get('to_addrs', [])]
        self.use_tls = config.get('use_tls', True)
        self.enabled = config.get('enabled', False)

    def publish(self, markdown_content: str, results: list,
                digest_name: str = "AI Daily Digest") -> dict:
        """发送邮件"""
        if not self.enabled:
            return {'status': 'disabled'}

        date_str = datetime.now().strftime('%Y年%m月%d日')
        subject = f"{digest_name} - {date_str}"

        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = self.from_addr
        msg['To'] = ', '.join(self.to_addrs)

        # Plain text 版本（Markdown 降级）
        plain = markdown_content
        msg.attach(MIMEText(plain, 'plain', 'utf-8'))

        # HTML 版本
        html = self._md_to_html(markdown_content)
        msg.attach(MIMEText(html, 'html', 'utf-8'))

        # 发送
        try:
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            if self.use_tls:
                server.starttls()
            server.login(self.smtp_user, self.smtp_password)
            server.sendmail(self.from_addr, self.to_addrs, msg.as_string())
            server.quit()
            return {'status': 'success', 'sent_to': self.to_addrs}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @staticmethod
    def _md_to_html(md: str) -> str:
        """简易 Markdown → HTML 转换"""
        import re
        html = md
        html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
        html = re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2">\1</a>', html)
        html = html.replace('\n\n', '</p><p>')
        return f"<p>{html}</p>"
