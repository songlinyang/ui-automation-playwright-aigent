# ai_pipeline.py
# -*- coding: utf-8 -*-
"""
AI 驱动 UI 自动化测试 Pipeline

串联整个半自动流程：页面分析 → 元素 JSON → Page class → Flow + Test
"""

from pathlib import Path
import time

from ai_engine.ai_client import AIClient
from ai_engine.page_analyzer import PageAnalyzer
from ai_engine.element_generator import ElementGenerator
from ai_engine.page_class_generator import PageClassGenerator
from ai_engine.flow_generator import FlowGenerator
from framework.core.logger import get_logger

logger = get_logger()


class AIPipeline:
    """串联整个半自动流程，每步返回结果供用户审阅"""

    def __init__(self):
        """初始化 Pipeline，创建各个组件"""
        logger.info("[AI Pipeline] 初始化 AI Pipeline")

        # 创建 AI 客户端（所有组件共享）
        self.ai_client = AIClient()

        # 创建各个生成器
        self.page_analyzer = PageAnalyzer(self.ai_client)
        self.element_generator = ElementGenerator()
        self.page_class_generator = PageClassGenerator(self.ai_client)
        self.flow_generator = FlowGenerator(self.ai_client)

        logger.info("[AI Pipeline] AI Pipeline 初始化完成")

    def step1_analyze_page(
        self,
        url: str,
        target: str,
        use_auth: bool = False,
        headless: bool = True,
    ) -> dict:
        """
        Step 1: 分析页面元素

        :param url: 目标页面 URL
        :param target: 目标区域描述（如"登录表单区域"）
        :param use_auth: 是否使用 storage_state 登录态
        :param headless: 是否无头模式
        :return: AI 分析结果（dict）
        """
        logger.info(f"[AI Pipeline] Step 1: 分析页面 {url}")

        t = time.time()
        result = self.page_analyzer.analyze(url, target, use_auth, headless)

        logger.info(
            f"[AI Pipeline] Step 1 完成，识别到 {len(result.get('elements', []))} 个元素，"
            f"耗时 {time.time() - t:.1f}s"
        )
        return result

    def step2_generate_elements(
        self,
        analysis_result: dict,
        page_name: str,
    ) -> Path:
        """
        Step 2: 生成元素定位 JSON

        :param analysis_result: Step 1 的分析结果
        :param page_name: 页面名称（snake_case）
        :return: JSON 文件路径
        """
        logger.info(f"[AI Pipeline] Step 2: 生成元素 JSON {page_name}")

        t = time.time()
        json_path = self.element_generator.generate(analysis_result, page_name)

        logger.info(f"[AI Pipeline] Step 2 完成，JSON 已保存: {json_path}，耗时 {time.time() - t:.1f}s")
        return json_path

    def step3_generate_page_class(self, page_name: str) -> tuple[str, Path]:
        """
        Step 3: 生成 Page Object class

        :param page_name: 页面名称（snake_case）
        :return: (代码字符串, 保存路径)
        """
        logger.info(f"[AI Pipeline] Step 3: 生成 Page class {page_name}")

        # 加载元素 JSON
        t = time.time()
        elements_json = self.element_generator.load(page_name)

        # 生成代码
        code = self.page_class_generator.generate(elements_json, page_name)

        # 保存代码
        file_path = self.page_class_generator.save(code, page_name)

        logger.info(
            f"[AI Pipeline] Step 3 完成，Page class 已保存: {file_path}，耗时 {time.time() - t:.1f}s"
        )
        return code, file_path

    def step4_generate_flow(
        self,
        page_name: str,
        test_cases: str,
        module_name: str,
    ) -> tuple[dict[str, str], tuple[Path, Path]]:
        """
        Step 4: 生成 Flow 和 Test 代码

        :param page_name: 页面名称（snake_case）
        :param test_cases: 自然语言测试用例
        :param module_name: 模块名称（snake_case）
        :return: ({"flow": flow_code, "test": test_code}, (flow_path, test_path))
        """
        logger.info(f"[AI Pipeline] Step 4: 生成 Flow + Test {module_name}")

        # 读取 Page class 代码
        t = time.time()
        page_class_path = Path("pages") / f"{page_name}.py"
        if not page_class_path.exists():
            raise FileNotFoundError(f"Page class 文件不存在: {page_class_path}")

        with open(page_class_path, "r", encoding="utf-8") as f:
            page_class_code = f.read()

        # 生成 Flow + Test
        result = self.flow_generator.generate(
            page_class_code, test_cases, module_name
        )

        # 保存代码
        flow_path, test_path = self.flow_generator.save(
            result["flow"], result["test"], module_name
        )

        logger.info(
            f"[AI Pipeline] Step 4 完成，Flow: {flow_path}, Test: {test_path}，"
            f"耗时 {time.time() - t:.1f}s"
        )
        return result, (flow_path, test_path)

    def run_all(
        self,
        url: str,
        target: str,
        test_cases: str,
        page_name: str,
        module_name: str,
        use_auth: bool = False,
        headless: bool = True,
    ) -> dict:
        """
        一键执行完整流程（跳过审阅，用于信任度高的场景）

        :param url: 目标页面 URL
        :param target: 目标区域描述
        :param test_cases: 自然语言测试用例
        :param page_name: 页面名称（snake_case）
        :param module_name: 模块名称（snake_case）
        :param use_auth: 是否使用 storage_state 登录态
        :param headless: 是否无头模式
        :return: 包含所有生成结果的字典
        """
        logger.info("[AI Pipeline] 开始执行完整流程")
        total_start = time.time()

        # Step 1: 分析页面
        analysis_result = self.step1_analyze_page(url, target, use_auth, headless)

        # Step 2: 生成元素 JSON
        json_path = self.step2_generate_elements(analysis_result, page_name)

        # Step 3: 生成 Page class
        page_code, page_path = self.step3_generate_page_class(page_name)

        # Step 4: 生成 Flow + Test
        flow_test_result, (flow_path, test_path) = self.step4_generate_flow(
            page_name, test_cases, module_name
        )

        logger.info(
            f"[AI Pipeline] 完整流程执行完成，总耗时 {time.time() - total_start:.1f}s"
        )

        return {
            "analysis_result": analysis_result,
            "elements_json_path": str(json_path),
            "page_class_code": page_code,
            "page_class_path": str(page_path),
            "flow_code": flow_test_result["flow"],
            "test_code": flow_test_result["test"],
            "flow_path": str(flow_path),
            "test_path": str(test_path),
        }

    def get_status(self) -> dict:
        """
        获取当前 Pipeline 状态

        :return: 状态信息
        """
        return {
            "pages": self.element_generator.list_pages(),
            "page_classes": self.page_class_generator.list_pages(),
            "flows": self.flow_generator.list_flows(),
            "tests": self.flow_generator.list_tests(),
        }

    def cleanup_page(self, page_name: str) -> None:
        """
        清理指定页面的所有生成文件

        :param page_name: 页面名称
        """
        logger.info(f"[AI Pipeline] 清理页面: {page_name}")

        # 删除元素 JSON
        json_path = Path("elements") / f"{page_name}.json"
        if json_path.exists():
            json_path.unlink()
            logger.info(f"[AI Pipeline] 已删除: {json_path}")

        # 删除 Page class
        page_path = Path("pages") / f"{page_name}.py"
        if page_path.exists():
            page_path.unlink()
            logger.info(f"[AI Pipeline] 已删除: {page_path}")

        logger.info(f"[AI Pipeline] 页面清理完成: {page_name}")

    def cleanup_module(self, module_name: str) -> None:
        """
        清理指定模块的 Flow 和 Test 文件

        :param module_name: 模块名称
        """
        logger.info(f"[AI Pipeline] 清理模块: {module_name}")

        # 删除 Flow
        flow_path = Path("flows") / f"{module_name}_flow.py"
        if flow_path.exists():
            flow_path.unlink()
            logger.info(f"[AI Pipeline] 已删除: {flow_path}")

        # 删除 Test 目录
        test_dir = Path("tests") / module_name
        if test_dir.exists():
            import shutil
            shutil.rmtree(test_dir)
            logger.info(f"[AI Pipeline] 已删除: {test_dir}")

        logger.info(f"[AI Pipeline] 模块清理完成: {module_name}")


def main():
    """
    示例：使用 AI Pipeline 生成登录页面的自动化测试
    """
    pipeline = AIPipeline()

    # 示例 1: 分步执行（每步可审阅）
    print("\n===== 示例 1: 分步执行 =====\n")

    # Step 1: 分析页面
    print("Step 1: 分析页面元素...")
    analysis_result = pipeline.step1_analyze_page(
        url="http://vat.dev.dev.usaeu.com:8088",
        target="登录表单区域",
        use_auth=False,
        headless=True,
    )
    print(f"识别到 {len(analysis_result.get('elements', []))} 个元素")
    print(f"元素列表: {[e['name'] for e in analysis_result.get('elements', [])]}")

    # 用户可以在这里审阅 analysis_result，修改后继续

    # Step 2: 生成元素 JSON
    print("\nStep 2: 生成元素 JSON...")
    json_path = pipeline.step2_generate_elements(analysis_result, "login_page")
    print(f"JSON 已保存: {json_path}")

    # Step 3: 生成 Page class
    print("\nStep 3: 生成 Page class...")
    page_code, page_path = pipeline.step3_generate_page_class("login_page")
    print(f"Page class 已保存: {page_path}")

    # Step 4: 生成 Flow + Test
    print("\nStep 4: 生成 Flow + Test...")
    test_cases = """
【登录成功】
1. 打开登录页面
2. 输入用户名 guang
3. 输入密码 Aa123456
4. 点击登录按钮
5. 验证登录成功

【密码错误】
1. 打开登录页面
2. 输入用户名 guang
3. 输入密码 wrong_password
4. 点击登录按钮
5. 验证显示"账号或密码错误"
"""
    result, (flow_path, test_path) = pipeline.step4_generate_flow(
        "login_page", test_cases, "login"
    )
    print(f"Flow 已保存: {flow_path}")
    print(f"Test 已保存: {test_path}")

    # 示例 2: 一键执行（适合信任度高的场景）
    print("\n\n===== 示例 2: 一键执行 =====\n")

    result = pipeline.run_all(
        url="http://vat.dev.dev.usaeu.com:8088",
        target="登录表单区域",
        test_cases=test_cases,
        page_name="login_page_auto",
        module_name="login_auto",
        use_auth=False,
        headless=True,
    )

    print("一键执行完成！")
    print(f"元素 JSON: {result['elements_json_path']}")
    print(f"Page class: {result['page_class_path']}")
    print(f"Flow: {result['flow_path']}")
    print(f"Test: {result['test_path']}")

    # 查看状态
    print("\n\n===== Pipeline 状态 =====\n")
    status = pipeline.get_status()
    print(f"已生成的页面: {status['pages']}")
    print(f"已生成的 Page class: {status['page_classes']}")
    print(f"已生成的 Flow: {status['flows']}")
    print(f"已生成的 Test: {status['tests']}")


if __name__ == "__main__":
    main()
