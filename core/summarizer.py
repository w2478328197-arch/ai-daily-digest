"""
AI 总结模块 - 核心创新点
接收原始内容，输出 AI 总结，替代传统翻译
支持多 Provider：OpenAI / Gemini / DeepSeek / Anthropic
"""

import os
import re
from dataclasses import dataclass
from typing import Optional

# Provider 映射
PROVIDERS = {}


@dataclass
class SummaryResult:
    """总结结果"""
    original_title: str
    summary: str           # AI 生成的总结
    url: str
    source: str
    category: str
    success: bool = True
    error: Optional[str] = None


def register_provider(name: str):
    """装饰器：注册 AI Provider"""
    def decorator(cls):
        PROVIDERS[name] = cls
        return cls
    return decorator


@register_provider("openai")
class OpenAISummarizer:
    """OpenAI GPT 总结"""

    def __init__(self, config: dict):
        import openai
        self.model = config.get('model', 'gpt-4o-mini')
        api_key = config.get('api_key', '').replace('${OPENAI_API_KEY}', os.getenv('OPENAI_API_KEY', ''))
        base_url = config.get('base_url', 'https://api.openai.com/v1')
        self.client = openai.OpenAI(api_key=api_key, base_url=base_url)
        self.prompt_template = config.get('summary_prompt', '')

    def summarize(self, title: str, content: str, prompt_template: str = '') -> str:
        prompt = prompt_template or self.prompt_template
        prompt = prompt.format(title=title, content=content[:1500])

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "你是一个专业的内容编辑，擅长提取文章核心信息。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=200,
        )
        return response.choices[0].message.content.strip()


@register_provider("gemini")
class GeminiSummarizer:
    """Google Gemini 总结"""

    def __init__(self, config: dict):
        import google.genai as genai
        api_key = config.get('api_key', '').replace('${GEMINI_API_KEY}', os.getenv('GEMINI_API_KEY', ''))
        genai.configure(api_key=api_key)
        self.model = config.get('model', 'gemini-2.0-flash')
        self.prompt_template = config.get('summary_prompt', '')

    def summarize(self, title: str, content: str, prompt_template: str = '') -> str:
        prompt = (prompt_template or self.prompt_template).format(
            title=title, content=content[:1500]
        )
        import google.genai as genai
        client = genai.Client()
        response = client.models.generate_content(
            model=self.model,
            contents=prompt,
        )
        return response.text.strip()


@register_provider("deepseek")
class DeepSeekSummarizer:
    """DeepSeek 总结"""

    def __init__(self, config: dict):
        import openai
        api_key = config.get('api_key', '').replace('${DEEPSEEK_API_KEY}', os.getenv('DEEPSEEK_API_KEY', ''))
        base_url = config.get('base_url', 'https://api.deepseek.com/v1')
        self.client = openai.OpenAI(api_key=api_key, base_url=base_url)
        self.model = config.get('model', 'deepseek-chat')
        self.prompt_template = config.get('summary_prompt', '')

    def summarize(self, title: str, content: str, prompt_template: str = '') -> str:
        prompt = (prompt_template or self.prompt_template).format(
            title=title, content=content[:1500]
        )
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=200,
        )
        return response.choices[0].message.content.strip()


@register_provider("anthropic")
class AnthropicSummarizer:
    """Anthropic Claude 总结"""

    def __init__(self, config: dict):
        import anthropic
        api_key = config.get('api_key', '').replace('${ANTHROPIC_API_KEY}', os.getenv('ANTHROPIC_API_KEY', ''))
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = config.get('model', 'claude-3-5-haiku')
        self.prompt_template = config.get('summary_prompt', '')

    def summarize(self, title: str, content: str, prompt_template: str = '') -> str:
        prompt = (prompt_template or self.prompt_template).format(
            title=title, content=content[:1500]
        )
        response = self.client.messages.create(
            model=self.model,
            max_tokens=200,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        return response.content[0].text.strip()


class BatchSummarizer:
    """批量总结协调器"""

    def __init__(self, config: dict):
        self.config = config
        self.prompt_template = config.get('summary_prompt', '')
        self.batch_size = config.get('batch_size', 5)
        self.max_retries = config.get('max_retries', 2)
        self.timeout = config.get('timeout', 30)

        # 初始化 Provider
        provider_name = config.get('provider', 'openai')
        provider_config = config.get(provider_name, {})
        if provider_name not in PROVIDERS:
            raise ValueError(f"未知的 AI Provider: {provider_name}，可用: {list(PROVIDERS.keys())}")
        self.provider = PROVIDERS[provider_name](provider_config)

    def batch_summarize(self, items: list) -> list[SummaryResult]:
        """批量处理，输出总结结果列表"""
        results = []
        total = len(items)

        for i, item in enumerate(items):
            print(f"    🤖 [{i+1}/{total}] 总结: {item.title[:40]}...")
            try:
                summary = self._summarize_with_retry(item)
                results.append(SummaryResult(
                    original_title=item.title,
                    summary=summary,
                    url=item.url,
                    source=item.source,
                    category=item.category,
                    success=True,
                ))
            except Exception as e:
                print(f"    ❌ 总结失败 [{item.title[:30]}]: {e}")
                results.append(SummaryResult(
                    original_title=item.title,
                    summary=f"（总结生成失败: {str(e)[:50]}）",
                    url=item.url,
                    source=item.source,
                    category=item.category,
                    success=False,
                    error=str(e),
                ))

        success_count = sum(1 for r in results if r.success)
        print(f"  ✅ 总结完成: {success_count}/{total} 成功")
        return results

    def _summarize_with_retry(self, item, retries: int = 0) -> str:
        try:
            return self.provider.summarize(
                title=item.title,
                content=item.content,
                prompt_template=self.prompt_template,
            )
        except Exception as e:
            if retries < self.max_retries:
                import time
                time.sleep(2 ** retries)
                return self._summarize_with_retry(item, retries + 1)
            raise e
