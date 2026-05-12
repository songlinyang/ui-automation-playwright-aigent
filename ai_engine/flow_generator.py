# ai_engine/flow_generator.py
# -*- coding: utf-8 -*-
"""
Flow 和 Test 代码生成器

读取 Page class + 测试用例，调用 AI 生成 Flow + Test 代码
"""

import re
from pathlib import Path
from typing import Optional, Dict, Tuple, List

from ai_engine.ai_client import AIClient
from framework.core.logger import get_logger

logger = get_logger()


class FlowGenerator:
    """读取 Page class + 测试用例，调用 AI 生成 Flow + Test 代码"""

    def __init__(
        self,
        ai_client: Optional[AIClient] = None,
        flows_dir: str = "flows",
        tests_dir: str = "tests",
    ):
        """
        初始化 Flow 生成器

        :param ai_client: AI 客户端实例，未传则自动创建
        :param flows_dir: Flow 输出目录
        :param tests_dir: Test 输出目录
        """
        self.ai_client = ai_client or AIClient()
        self.flows_dir = Path(flows_dir)
        self.tests_dir = Path(tests_dir)
        self.flows_dir.mkdir(parents=True, exist_ok=True)
        self.tests_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        page_class_code: str,
        test_cases: str,
        module_name: str,
    ) -> Dict[str, str]:
        """
        生成 Flow 和 Test 代码

        :param page_class_code: Page class 代码
        :param test_cases: 自然语言测试用例
        :param module_name: 模块名称（snake_case）
        :return: {"flow": flow_code, "test": test_code}
        """
        logger.info(f"[Flow Generator] 生成 Flow + Test: {module_name}")

        # 调用 AI 生成
        result = self.ai_client.generate_flow_and_tests(
            page_class_code, test_cases, module_name
        )

        # 解析返回结果
        combined_code = result.get("combined", "")

        # 分离 Flow 和 Test 代码
        flow_code, test_code = self._split_flow_and_test(combined_code)

        # 清理代码
        flow_code = self._clean_code(flow_code)
        test_code = self._clean_code(test_code)

        logger.info(f"[Flow Generator] Flow + Test 生成完成: {module_name}")

        return {"flow": flow_code, "test": test_code}

    def save(
        self,
        flow_code: str,
        test_code: str,
        module_name: str,
    ) -> Tuple[Path, Path]:
        """
        保存 Flow 和 Test 代码到文件

        :param flow_code: Flow 代码
        :param test_code: Test 代码
        :param module_name: 模块名称（snake_case）
        :return: (flow_path, test_path)
        """
        logger.info(f"[Flow Generator] 保存 Flow + Test: {module_name}")

        # 保存 Flow
        flow_path = self.flows_dir / f"{module_name}_flow.py"
        with open(flow_path, "w", encoding="utf-8") as f:
            f.write(flow_code)
        logger.info(f"[Flow Generator] Flow 已保存: {flow_path}")

        # 保存 Test（在 tests/{module_name}/ 目录下）
        test_module_dir = self.tests_dir / module_name
        test_module_dir.mkdir(parents=True, exist_ok=True)

        # 创建 __init__.py
        init_file = test_module_dir / "__init__.py"
        if not init_file.exists():
            init_file.touch()

        test_path = test_module_dir / f"test_{module_name}.py"
        with open(test_path, "w", encoding="utf-8") as f:
            f.write(test_code)
        logger.info(f"[Flow Generator] Test 已保存: {test_path}")

        return flow_path, test_path

    def generate_and_save(
        self,
        page_class_code: str,
        test_cases: str,
        module_name: str,
    ) -> Tuple[Path, Path]:
        """
        生成并保存 Flow + Test

        :param page_class_code: Page class 代码
        :param test_cases: 自然语言测试用例
        :param module_name: 模块名称
        :return: (flow_path, test_path)
        """
        result = self.generate(page_class_code, test_cases, module_name)
        return self.save(result["flow"], result["test"], module_name)

    def _split_flow_and_test(self, combined_code: str) -> Tuple[str, str]:
        """
        分离 Flow 和 Test 代码

        :param combined_code: AI 返回的组合代码
        :return: (flow_code, test_code)
        """
        # 查找分隔符
        flow_marker = "===== FLOW CODE ====="
        test_marker = "===== TEST CODE ====="

        if flow_marker in combined_code and test_marker in combined_code:
            # 按分隔符分割
            parts = combined_code.split(flow_marker)
            if len(parts) > 1:
                flow_and_test = parts[1].split(test_marker)
                if len(flow_and_test) == 2:
                    flow_code = flow_and_test[0].strip()
                    test_code = flow_and_test[1].strip()
                    return flow_code, test_code

        # 如果没有分隔符，尝试智能分割
        logger.warning("[Flow Generator] 未找到标准分隔符，尝试智能分割")

        # 查找第一个 class 定义（Flow）和第二个 class 定义（Test）
        class_pattern = r"(# .*?\.py\n.*?(?=# .*?\.py|$))"
        matches = re.findall(class_pattern, combined_code, re.DOTALL)

        if len(matches) >= 2:
            flow_code = matches[0].strip()
            test_code = matches[1].strip()
            return flow_code, test_code

        # 如果还是分不开，返回原始内容
        logger.error("[Flow Generator] 无法分离 Flow 和 Test 代码")
        return combined_code, ""

    def _clean_code(self, code: str) -> str:
        """
        清理 AI 生成的代码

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

    def validate_flow_code(self, code: str) -> bool:
        """
        验证 Flow 代码是否符合基本要求

        :param code: Flow 代码
        :return: 是否有效
        """
        # 检查是否包含类定义
        if "class " not in code:
            logger.error("[Flow Generator] Flow 代码中未找到类定义")
            return False

        # 检查是否继承 BaseFlow
        if "BaseFlow" not in code:
            logger.error("[Flow Generator] Flow 类未继承 BaseFlow")
            return False

        # 检查是否有 __init__ 方法
        if "def __init__" not in code:
            logger.error("[Flow Generator] Flow 类缺少 __init__ 方法")
            return False

        logger.info("[Flow Generator] Flow 代码验证通过")
        return True

    def validate_test_code(self, code: str) -> bool:
        """
        验证 Test 代码是否符合基本要求

        :param code: Test 代码
        :return: 是否有效
        """
        # 检查是否包含测试类或测试函数
        if "class Test" not in code and "def test_" not in code:
            logger.error("[Flow Generator] Test 代码中未找到测试类或测试函数")
            return False

        # 检查是否导入 pytest
        if "import pytest" not in code and "from pytest" not in code:
            logger.warning("[Flow Generator] Test 代码未导入 pytest（可能不影响执行）")

        logger.info("[Flow Generator] Test 代码验证通过")
        return True

    def list_flows(self) -> List[str]:
        """
        列出所有已生成的 Flow

        :return: Flow 名称列表
        """
        py_files = list(self.flows_dir.glob("*_flow.py"))
        flow_names = [f.stem.replace("_flow", "") for f in py_files]
        logger.info(f"[Flow Generator] 已生成的 Flow: {flow_names}")
        return flow_names

    def list_tests(self) -> List[str]:
        """
        列出所有已生成的 Test 模块

        :return: Test 模块名称列表
        """
        test_dirs = [d for d in self.tests_dir.iterdir() if d.is_dir() and d.name != "__pycache__"]
        test_names = [d.name for d in test_dirs]
        logger.info(f"[Flow Generator] 已生成的 Test 模块: {test_names}")
        return test_names
