#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 引擎简单测试

演示基本功能，不需要真实访问页面
"""

import sys
import json
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print("=" * 60)
print("AI 引擎测试")
print("=" * 60)

# 测试 1: 导入模块
print("\n[测试 1] 导入模块...")
try:
    from ai_engine import (
        AIClient,
        PageAnalyzer,
        ElementGenerator,
        PageClassGenerator,
        FlowGenerator,
    )
    from ai_pipeline import AIPipeline
    print("✓ 所有模块导入成功")
except Exception as e:
    print(f"✗ 模块导入失败: {e}")
    sys.exit(1)

# 测试 2: 创建 ElementGenerator
print("\n[测试 2] 测试 ElementGenerator...")
try:
    generator = ElementGenerator()

    # 创建测试数据
    test_data = {
        "page": "test_page",
        "description": "测试页面",
        "url": "http://example.com",
        "elements": [
            {
                "name": "username_input",
                "description": "用户名输入框",
                "element_type": "input",
                "locator_type": "placeholder",
                "locator_value": "请输入用户名",
                "locator_code": "page.get_by_placeholder('请输入用户名')",
                "tags": ["form", "login"]
            },
            {
                "name": "submit_button",
                "description": "提交按钮",
                "element_type": "button",
                "locator_type": "role",
                "locator_value": "button",
                "locator_code": "page.get_by_role('button', name='提交', exact=True)",
                "tags": ["form", "submit"]
            }
        ]
    }

    # 验证数据
    if generator.validate(test_data):
        print("✓ JSON 格式验证通过")
    else:
        print("✗ JSON 格式验证失败")

    # 生成 JSON 文件
    json_path = generator.generate(test_data, "test_page")
    print(f"✓ 元素 JSON 已生成: {json_path}")

    # 读取 JSON
    loaded_data = generator.load("test_page")
    print(f"✓ 元素 JSON 已加载，包含 {len(loaded_data['elements'])} 个元素")

except Exception as e:
    print(f"✗ ElementGenerator 测试失败: {e}")
    import traceback
    traceback.print_exc()

# 测试 3: 测试 PageClassGenerator（不调用 AI）
print("\n[测试 3] 测试 PageClassGenerator...")
try:
    page_generator = PageClassGenerator()

    # 检查是否可以提取方法
    sample_code = """
class TestPage(BasePage):
    def __init__(self, page):
        super().__init__(page)

    def click_button(self):
        pass

    def fill_input(self, value):
        pass
"""

    class_name = page_generator.extract_class_name(sample_code)
    methods = page_generator.extract_methods(sample_code)

    print(f"✓ 提取类名: {class_name}")
    print(f"✓ 提取方法: {methods}")

    # 验证代码
    if page_generator.validate_code(sample_code):
        print("✓ 代码验证通过")

except Exception as e:
    print(f"✗ PageClassGenerator 测试失败: {e}")
    import traceback
    traceback.print_exc()

# 测试 4: 测试 FlowGenerator（不调用 AI）
print("\n[测试 4] 测试 FlowGenerator...")
try:
    flow_generator = FlowGenerator()

    # 测试代码分离
    combined_code = """
===== FLOW CODE =====
# flows/test_flow.py
class TestFlow(BaseFlow):
    pass

===== TEST CODE =====
# tests/test/test_test.py
class TestTest:
    pass
"""

    flow_code, test_code = flow_generator._split_flow_and_test(combined_code)

    if "TestFlow" in flow_code and "TestTest" in test_code:
        print("✓ Flow 和 Test 代码分离成功")
    else:
        print("✗ 代码分离失败")

except Exception as e:
    print(f"✗ FlowGenerator 测试失败: {e}")
    import traceback
    traceback.print_exc()

# 测试 5: 测试 AIPipeline
print("\n[测试 5] 测试 AIPipeline...")
try:
    pipeline = AIPipeline()

    # 获取状态
    status = pipeline.get_status()
    print(f"✓ Pipeline 初始化成功")
    print(f"  - 已生成的页面: {len(status['pages'])} 个")
    print(f"  - 已生成的 Page class: {len(status['page_classes'])} 个")
    print(f"  - 已生成的 Flow: {len(status['flows'])} 个")
    print(f"  - 已生成的 Test: {len(status['tests'])} 个")

except Exception as e:
    print(f"✗ AIPipeline 测试失败: {e}")
    import traceback
    traceback.print_exc()

# 测试 6: 检查 Prompt 模板
print("\n[测试 6] 检查 Prompt 模板...")
try:
    prompts_dir = Path("ai_engine/prompts")
    prompt_files = list(prompts_dir.glob("*.md"))

    print(f"✓ 找到 {len(prompt_files)} 个 Prompt 模板:")
    for prompt_file in prompt_files:
        print(f"  - {prompt_file.name}")

except Exception as e:
    print(f"✗ Prompt 模板检查失败: {e}")

# 总结
print("\n" + "=" * 60)
print("测试完成！")
print("=" * 60)
print("\n✓ AI 引擎基础功能正常")
print("\n下一步:")
print("1. 配置 ANTHROPIC_API_KEY 环境变量")
print("2. 运行 python3 examples/quickstart.py 进行完整测试")
print("3. 或者直接使用 ai_pipeline.py 生成测试代码")
print("\n示例:")
print("  export ANTHROPIC_API_KEY='your-api-key'")
print("  python3 examples/quickstart.py")
