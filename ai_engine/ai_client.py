# ai_engine/ai_client.py
# -*- coding: utf-8 -*-
"""
AI 客户端封装

统一管理 Claude / DeepSeek API 调用、重试、token 统计
通过 config.yaml 中的 ai.provider 字段切换引擎
"""

import os
import time
from pathlib import Path
from typing import Any, Optional, Dict

from ai_engine.knowledge_loader import load_knowledge
from framework.core.config_loader import get_config
from framework.core.logger import get_logger

logger = get_logger()

# 支持的 provider 列表
SUPPORTED_PROVIDERS = ("claude", "deepseek")

# provider 对应的默认模型
DEFAULT_MODELS = {
    "claude": "claude-sonnet-4-20250514",
    "deepseek": "deepseek-chat",
}

# provider 对应的环境变量名
ENV_KEY_NAMES = {
    "claude": "ANTHROPIC_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
}

# DeepSeek API base URL
DEEPSEEK_BASE_URL = "https://api.deepseek.com"


class AIClient:
    """Claude / DeepSeek API 封装，统一管理调用、重试、token 统计"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        provider: Optional[str] = None,
    ):
        """
        初始化 AI 客户端

        :param api_key: API Key，未传则从环境变量或配置读取
        :param model: 模型名称，未传则从配置/默认值读取
        :param provider: AI 提供商 ("claude" 或 "deepseek")，未传则从配置读取
        """
        config = get_config()
        ai_cfg = config.get("ai", {})

        # 确定 provider
        self.provider = provider or ai_cfg.get("provider", "claude")
        if self.provider not in SUPPORTED_PROVIDERS:
            raise ValueError(
                f"不支持的 AI provider: {self.provider}，"
                f"支持的 provider: {SUPPORTED_PROVIDERS}"
            )

        # API Key 优先级：参数 > 环境变量 > 配置文件
        env_key_name = ENV_KEY_NAMES[self.provider]
        self.api_key = (
            api_key
            or os.getenv(env_key_name)
            or ai_cfg.get("api_key")
        )
        if not self.api_key:
            raise ValueError(
                f"{self.provider} API Key 未配置，请设置环境变量 {env_key_name} "
                "或在 configs/config.yaml 的 ai.api_key 中配置"
            )

        # 模型名称
        default_model = DEFAULT_MODELS[self.provider]
        self.model = model or ai_cfg.get("model", default_model)

        # 其他配置
        self.max_tokens = ai_cfg.get("max_tokens", 4096)
        self.temperature = ai_cfg.get("temperature", 0.1)

        # 重试配置
        self.max_retries = ai_cfg.get("max_retries", 3)
        self.initial_retry_delay = ai_cfg.get("initial_retry_delay", 2.0)

        # 初始化对应的 SDK 客户端
        self._init_client()

        # 加载 CLAUDE.md 元素定位知识（实例级缓存，整个 pipeline 生命周期内复用）
        self._claude_md_knowledge = load_knowledge()

        logger.info(f"[AI Client] 初始化完成，provider: {self.provider}，模型: {self.model}")

    def _init_client(self):
        """根据 provider 初始化对应的 SDK 客户端"""
        if self.provider == "claude":
            from anthropic import Anthropic
            self._client = Anthropic(api_key=self.api_key)
        elif self.provider == "deepseek":
            from openai import OpenAI
            self._client = OpenAI(
                api_key=self.api_key,
                base_url=DEEPSEEK_BASE_URL,
            )

    def _load_prompt_template(self, template_name: str) -> str:
        """
        加载 Prompt 模板文件

        :param template_name: 模板文件名（不含路径）
        :return: 模板内容
        """
        prompt_dir = Path(__file__).parent / "prompts"
        template_path = prompt_dir / template_name

        if not template_path.exists():
            raise FileNotFoundError(f"Prompt 模板文件不存在: {template_path}")

        with open(template_path, "r", encoding="utf-8") as f:
            return f.read()

    def _build_system_prompt(self, system_prompt: str):
        """
        构建 system prompt，附加 CLAUDE.md 知识库

        :param system_prompt: 原始 system prompt
        :return: 构建后的 system prompt（Claude 返回 list，DeepSeek 返回 str）
        """
        if not self._claude_md_knowledge:
            return system_prompt

        knowledge_block = (
            "## 项目元素定位知识库（从 CLAUDE.md 动态加载）\n\n"
            "当分析 TradingKey 相关页面时，必须严格遵循以下定位规则。"
            "这些信息来自实际运行测试后的验证，是最新的、经过确认的。\n\n"
            + self._claude_md_knowledge
        )

        if self.provider == "claude":
            # Claude 支持 system 为 list 格式 + cache_control
            return [
                {"type": "text", "text": system_prompt},
                {
                    "type": "text",
                    "text": knowledge_block,
                    "cache_control": {"type": "ephemeral", "ttl": "5m"},
                },
            ]
        else:
            # DeepSeek 使用纯文本 system prompt
            return f"{system_prompt}\n\n{knowledge_block}"

    def _call_claude(self, system_prompt: str, user_message: str) -> Any:
        """调用 Claude API，返回 (content_text, usage_info)"""
        response = self._client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )
        content = response.content[0].text
        usage = {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
        }
        if hasattr(response.usage, "cache_creation_input_tokens"):
            usage["cache_creation"] = response.usage.cache_creation_input_tokens
            usage["cache_read"] = response.usage.cache_read_input_tokens
        return content, usage

    def _call_deepseek(self, system_prompt: str, user_message: str) -> Any:
        """调用 DeepSeek API（OpenAI 兼容格式），返回 (content_text, usage_info)"""
        response = self._client.chat.completions.create(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )
        content = response.choices[0].message.content
        usage = {
            "input_tokens": response.usage.prompt_tokens if response.usage else 0,
            "output_tokens": response.usage.completion_tokens if response.usage else 0,
        }
        return content, usage

    def _call_api(self, system_prompt: str, user_message: str) -> str:
        """
        调用 AI API（根据 provider 自动路由）

        :param system_prompt: 系统提示词
        :param user_message: 用户消息
        :return: AI 响应内容
        """
        msg_size = len(user_message)
        logger.info(
            f"[AI Client] 调用 API，provider: {self.provider}，模型: {self.model}，"
            f"消息大小: {msg_size} 字符"
        )

        # 构建完整 system prompt（附加知识库）
        full_system = self._build_system_prompt(system_prompt)

        t = time.time()
        try:
            if self.provider == "claude":
                content, usage = self._call_claude(full_system, user_message)
            elif self.provider == "deepseek":
                content, usage = self._call_deepseek(full_system, user_message)
            else:
                raise ValueError(f"未实现的 provider: {self.provider}")

            # 统计 token 使用
            elapsed = time.time() - t
            cache_info = ""
            if usage.get("cache_creation"):
                cache_info = (
                    f"，缓存创建: {usage['cache_creation']}"
                    f"，缓存读取: {usage['cache_read']}"
                )
            logger.info(
                f"[AI Client] API 调用成功，耗时 {elapsed:.1f}s，"
                f"输入 tokens: {usage['input_tokens']}，"
                f"输出 tokens: {usage['output_tokens']}"
                f"{cache_info}"
            )

            return content

        except Exception as e:
            logger.error(f"[AI Client] API 调用失败（耗时 {time.time() - t:.1f}s）: {e}")
            raise

    def analyze_page(self, dom_content: str, target: str) -> str:
        """
        分析页面元素

        :param dom_content: 页面 DOM 内容
        :param target: 目标区域描述
        :return: AI 分析结果（JSON 格式字符串）
        """
        logger.info(f"[AI Client] 开始分析页面元素，目标区域: {target}")

        system_prompt = self._load_prompt_template("analyze_page.md")

        user_message = f"""请分析以下页面的 DOM 结构，识别"{target}"区域的可交互元素。

DOM 内容：
```html
{dom_content}
```

请按照系统提示的 JSON Schema 格式输出分析结果。
"""

        result = self._call_api(system_prompt, user_message)

        logger.info("[AI Client] 页面元素分析完成")
        return result

    def generate_page_class(self, elements_json: str, page_name: str) -> str:
        """
        生成 Page Object class 代码

        :param elements_json: 元素定位 JSON 字符串
        :param page_name: 页面名称
        :return: Python 代码字符串
        """
        logger.info(f"[AI Client] 开始生成 Page class: {page_name}")

        system_prompt = self._load_prompt_template("generate_page_class.md")

        user_message = f"""请根据以下元素定位 JSON 生成 Page Object class。

页面名称：{page_name}

元素定位 JSON：
```json
{elements_json}
```

请按照系统提示生成完整的 Python 代码。
"""

        result = self._call_api(system_prompt, user_message)

        logger.info(f"[AI Client] Page class 生成完成: {page_name}")
        return result

    def generate_flow_and_tests(
        self,
        page_class_code: str,
        test_cases: str,
        module_name: str,
    ) -> Dict[str, str]:
        """
        生成 Flow + Test 代码

        :param page_class_code: Page class 代码
        :param test_cases: 自然语言测试用例
        :param module_name: 模块名称
        :return: {"flow": flow_code, "test": test_code}
        """
        logger.info(f"[AI Client] 开始生成 Flow + Test: {module_name}")

        system_prompt = self._load_prompt_template("generate_flow.md")

        user_message = f"""请根据以下 Page class 和测试用例生成 Flow 和 Test 代码。

模块名称：{module_name}

Page class 代码：
```python
{page_class_code}
```

测试用例：
```
{test_cases}
```

请按照系统提示分别生成 Flow 和 Test 代码。
"""

        result = self._call_api(system_prompt, user_message)

        logger.info(f"[AI Client] Flow + Test 生成完成: {module_name}")

        return {"combined": result}
