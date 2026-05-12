# ai_engine/page_class_generator.py
# -*- coding: utf-8 -*-
"""
Page Object Class 代码生成器

读取元素 JSON，调用 AI 生成 Page Object Python class
"""

import json
import re
from pathlib import Path
from typing import Optional, Union, List

from ai_engine.ai_client import AIClient
from framework.core.logger import get_logger

logger = get_logger()


class PageClassGenerator:
    """读取元素 JSON，调用 AI 生成 Page Object Python class"""

    def __init__(self, ai_client: Optional[AIClient] = None, pages_dir: str = "pages"):
        """
        初始化 Page class 生成器

        :param ai_client: AI 客户端实例，未传则自动创建
        :param pages_dir: Page class 输出目录
        """
        self.ai_client = ai_client or AIClient()
        self.pages_dir = Path(pages_dir)
        self.pages_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, elements_json: Union[dict, str], page_name: str) -> str:
        """
        生成 Page Object class 代码

        :param elements_json: 元素定位 JSON（dict 或 JSON 字符串）
        :param page_name: 页面名称（snake_case）
        :return: 生成的 Python 代码
        """
        logger.info(f"[Page Class Generator] 生成 Page class: {page_name}")

        # 如果是字符串，转为 dict
        if isinstance(elements_json, str):
            cleaned = elements_json.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(r"^```(?:json)?\s*\n?", "", cleaned)
                cleaned = re.sub(r"\n?```\s*$", "", cleaned)
                cleaned = cleaned.strip()
            elements_json = json.loads(cleaned)

        # 转为 JSON 字符串传给 AI
        elements_json_str = json.dumps(elements_json, ensure_ascii=False, indent=2)

        # 调用 AI 生成代码
        code = self.ai_client.generate_page_class(elements_json_str, page_name)

        # 清理代码（移除可能的 markdown 代码块标记）
        code = self._clean_code(code)

        logger.info(f"[Page Class Generator] Page class 生成完成: {page_name}")
        return code

    def save(self, code: str, page_name: str) -> Path:
        """
        保存 Page class 代码到文件

        :param code: Python 代码
        :param page_name: 页面名称（snake_case）
        :return: 保存的文件路径
        """
        file_path = self.pages_dir / f"{page_name}.py"

        logger.info(f"[Page Class Generator] 保存 Page class: {file_path}")

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(code)

        logger.info(f"[Page Class Generator] Page class 已保存: {file_path}")
        return file_path

    def generate_and_save(self, elements_json: Union[dict, str], page_name: str) -> Path:
        """
        生成并保存 Page class

        :param elements_json: 元素定位 JSON
        :param page_name: 页面名称
        :return: 保存的文件路径
        """
        code = self.generate(elements_json, page_name)
        return self.save(code, page_name)

    def _clean_code(self, code: str) -> str:
        """
        清理 AI 生成的代码

        移除可能的 markdown 代码块标记、多余空行等

        :param code: 原始代码
        :return: 清理后的代码
        """
        # 移除 markdown 代码块标记
        code = re.sub(r"```python\n?", "", code)
        code = re.sub(r"```\n?", "", code)

        # 移除开头和结尾的空白
        code = code.strip()

        # 确保文件以换行符结尾
        if not code.endswith("\n"):
            code += "\n"

        return code

    def extract_class_name(self, code: str) -> Optional[str]:
        """
        从代码中提取类名

        :param code: Python 代码
        :return: 类名，未找到则返回 None
        """
        match = re.search(r"class\s+(\w+)\s*\(", code)
        if match:
            return match.group(1)
        return None

    def extract_methods(self, code: str) -> List[str]:
        """
        从代码中提取所有公开方法名

        :param code: Python 代码
        :return: 方法名列表
        """
        # 匹配非私有方法（不以 _ 开头）
        pattern = r"def\s+([a-z][a-z0-9_]*)\s*\("
        methods = re.findall(pattern, code)

        # 过滤掉 __init__
        methods = [m for m in methods if m != "__init__"]

        return methods

    def validate_code(self, code: str) -> bool:
        """
        验证生成的代码是否符合基本要求

        :param code: Python 代码
        :return: 是否有效
        """
        # 检查是否包含类定义
        if "class " not in code:
            logger.error("[Page Class Generator] 代码中未找到类定义")
            return False

        # 检查是否继承 BasePage
        if "BasePage" not in code:
            logger.error("[Page Class Generator] 类未继承 BasePage")
            return False

        # 检查是否有 __init__ 方法
        if "def __init__" not in code:
            logger.error("[Page Class Generator] 类缺少 __init__ 方法")
            return False

        # 检查是否有导入语句
        if "from " not in code and "import " not in code:
            logger.error("[Page Class Generator] 代码缺少导入语句")
            return False

        logger.info("[Page Class Generator] 代码验证通过")
        return True

    def list_pages(self) -> List[str]:
        """
        列出所有已生成的 Page class

        :return: 页面名称列表
        """
        py_files = list(self.pages_dir.glob("*.py"))
        # 排除 __init__.py
        page_names = [f.stem for f in py_files if f.stem != "__init__"]
        logger.info(f"[Page Class Generator] 已生成的 Page class: {page_names}")
        return page_names
