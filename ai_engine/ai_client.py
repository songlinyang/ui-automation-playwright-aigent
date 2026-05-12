# ai_engine/ai_client.py
# -*- coding: utf-8 -*-
"""
AI 客户端封装

统一管理 Claude API 调用、重试、token 统计
"""

import os
import time
from pathlib import Path
from typing import Any, Optional, Dict

from anthropic import Anthropic, APIError, InternalServerError, RateLimitError, APITimeoutError
from ai_engine.knowledge_loader import load_knowledge
from framework.core.config_loader import get_config
from framework.core.logger import get_logger

logger = get_logger()


class AIClient:
    """Claude API 封装，统一管理调用、重试、token 统计"""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """
        初始化 AI 客户端

        :param api_key: Claude API Key，未传则从环境变量或配置读取
        :param model: 模型名称，未传则从配置读取
        """
        config = get_config()
        ai_cfg = config.get("ai", {})

        # API Key 优先级：参数 > 环境变量 > 配置文件
        self.api_key = (
            api_key
            or os.getenv("ANTHROPIC_API_KEY")
            or ai_cfg.get("api_key")
        )
        if not self.api_key:
            raise ValueError(
                "Claude API Key 未配置，请设置环境变量 ANTHROPIC_API_KEY "
                "或在 configs/config.yaml 的 ai.api_key 中配置"
            )

        # 模型名称
        self.model = model or ai_cfg.get("model", "claude-sonnet-4-20250514")

        # 其他配置
        self.max_tokens = ai_cfg.get("max_tokens", 4096)
        self.temperature = ai_cfg.get("temperature", 0.1)

        # 重试配置
        self.max_retries = ai_cfg.get("max_retries", 3)
        self.initial_retry_delay = ai_cfg.get("initial_retry_delay", 2.0)

        # 初始化 Anthropic 客户端
        self.client = Anthropic(api_key=self.api_key)

        # 加载 CLAUDE.md 元素定位知识（实例级缓存，整个 pipeline 生命周期内复用）
        self._claude_md_knowledge = load_knowledge()

        logger.info(f"[AI Client] 初始化完成，模型: {self.model}")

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

    def _call_api(self, system_prompt: str, user_message: str) -> str:
        """
        调用 Claude API

        :param system_prompt: 系统提示词
        :param user_message: 用户消息
        :return: AI 响应内容
        """
        msg_size = len(user_message)
        logger.info(
            f"[AI Client] 调用 API，模型: {self.model}，"
            f"消息大小: {msg_size} 字符"
        )

        # 构建 system prompt：模板 + CLAUDE.md 知识（如有）
        if self._claude_md_knowledge:
            system = [
                {
                    "type": "text",
                    "text": system_prompt,
                },
                {
                    "type": "text",
                    "text": (
                        "## 项目元素定位知识库（从 CLAUDE.md 动态加载）\n\n"
                        "当分析 TradingKey 相关页面时，必须严格遵循以下定位规则。"
                        "这些信息来自实际运行测试后的验证，是最新的、经过确认的。\n\n"
                        + self._claude_md_knowledge
                    ),
                    "cache_control": {"type": "ephemeral", "ttl": "5m"},
                },
            ]
        else:
            system = system_prompt

        t = time.time()
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=system,
                messages=[
                    {
                        "role": "user",
                        "content": user_message,
                    }
                ],
            )

            # 提取响应内容
            content = response.content[0].text

            # 统计 token 使用
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            cache_info = ""
            if hasattr(response.usage, "cache_creation_input_tokens"):
                cache_info = (
                    f"，缓存创建: {response.usage.cache_creation_input_tokens}"
                    f"，缓存读取: {response.usage.cache_read_input_tokens}"
                )
            elapsed = time.time() - t
            logger.info(
                f"[AI Client] API 调用成功，耗时 {elapsed:.1f}s，"
                f"输入 tokens: {input_tokens}，输出 tokens: {output_tokens}"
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

        # 加载 Prompt 模板
        system_prompt = self._load_prompt_template("analyze_page.md")

        # 构建用户消息
        user_message = f"""请分析以下页面的 DOM 结构，识别"{target}"区域的可交互元素。

DOM 内容：
```html
{dom_content}
```

请按照系统提示的 JSON Schema 格式输出分析结果。
"""

        # 调用 API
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

        # 加载 Prompt 模板
        system_prompt = self._load_prompt_template("generate_page_class.md")

        # 构建用户消息
        user_message = f"""请根据以下元素定位 JSON 生成 Page Object class。

页面名称：{page_name}

元素定位 JSON：
```json
{elements_json}
```

请按照系统提示生成完整的 Python 代码。
"""

        # 调用 API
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

        # 加载 Prompt 模板
        system_prompt = self._load_prompt_template("generate_flow.md")

        # 构建用户消息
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

        # 调用 API
        result = self._call_api(system_prompt, user_message)

        logger.info(f"[AI Client] Flow + Test 生成完成: {module_name}")

        # 解析返回结果（假设 AI 返回格式为 flow 和 test 分隔）
        return {"combined": result}
