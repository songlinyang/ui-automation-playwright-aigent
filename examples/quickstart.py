#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI 引擎快速开始示例

演示如何使用 AI Pipeline 生成 UI 自动化测试代码
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from ai_pipeline import AIPipeline


def example_step_by_step():
    """示例 1: 分步执行（推荐）"""
    print("\n" + "=" * 60)
    print("示例 1: 分步执行 AI Pipeline")
    print("=" * 60 + "\n")

    pipeline = AIPipeline()

    # Step 1: 分析页面元素
    print("Step 1: 分析页面元素...")
    print("-" * 60)

    url = input("请输入目标页面 URL（回车使用默认）: ").strip()
    if not url:
        url = "http://vat.dev.dev.usaeu.com:8088"
        print(f"使用默认 URL: {url}")

    target = input("请输入目标区域描述（回车使用默认）: ").strip()
    if not target:
        target = "登录表单区域"
        print(f"使用默认描述: {target}")

    try:
        analysis_result = pipeline.step1_analyze_page(
            url=url,
            target=target,
            use_auth=False,
            headless=True,
        )

        print(f"\n✓ 识别到 {len(analysis_result.get('elements', []))} 个元素:")
        for element in analysis_result.get("elements", []):
            print(f"  - {element['name']}: {element['description']}")

    except Exception as e:
        print(f"\n✗ 页面分析失败: {e}")
        return

    # Step 2: 生成元素 JSON
    print("\n" + "-" * 60)
    print("Step 2: 生成元素定位 JSON...")
    print("-" * 60)

    page_name = input("请输入页面名称（snake_case，回车使用默认）: ").strip()
    if not page_name:
        page_name = "demo_page"
        print(f"使用默认名称: {page_name}")

    try:
        json_path = pipeline.step2_generate_elements(analysis_result, page_name)
        print(f"\n✓ 元素 JSON 已保存: {json_path}")
        print(f"  可以手动编辑 {json_path} 调整元素定位")

    except Exception as e:
        print(f"\n✗ JSON 生成失败: {e}")
        return

    # Step 3: 生成 Page Object class
    print("\n" + "-" * 60)
    print("Step 3: 生成 Page Object class...")
    print("-" * 60)

    confirm = input("是否继续生成 Page class？(y/n，回车默认 y): ").strip().lower()
    if confirm and confirm != "y":
        print("已取消")
        return

    try:
        page_code, page_path = pipeline.step3_generate_page_class(page_name)
        print(f"\n✓ Page class 已保存: {page_path}")
        print(f"  可以手动编辑 {page_path} 调整代码")

    except Exception as e:
        print(f"\n✗ Page class 生成失败: {e}")
        return

    # Step 4: 生成 Flow + Test
    print("\n" + "-" * 60)
    print("Step 4: 生成 Flow 和 Test 代码...")
    print("-" * 60)

    print("\n请输入测试用例（自然语言描述，输入空行结束）:")
    print("示例格式:")
    print("【登录成功】")
    print("1. 打开登录页面")
    print("2. 输入用户名 admin")
    print("3. 点击登录按钮")
    print("4. 验证登录成功")
    print()

    test_cases_lines = []
    while True:
        line = input()
        if not line:
            break
        test_cases_lines.append(line)

    if not test_cases_lines:
        print("未输入测试用例，使用默认示例...")
        test_cases = """
【功能测试】
1. 打开页面
2. 执行操作
3. 验证结果
"""
    else:
        test_cases = "\n".join(test_cases_lines)

    module_name = input("\n请输入模块名称（snake_case，回车使用默认）: ").strip()
    if not module_name:
        module_name = "demo"
        print(f"使用默认名称: {module_name}")

    try:
        result, (flow_path, test_path) = pipeline.step4_generate_flow(
            page_name, test_cases, module_name
        )
        print(f"\n✓ Flow 已保存: {flow_path}")
        print(f"✓ Test 已保存: {test_path}")

    except Exception as e:
        print(f"\n✗ Flow/Test 生成失败: {e}")
        return

    # 完成
    print("\n" + "=" * 60)
    print("✓ 所有步骤完成！")
    print("=" * 60)
    print(f"\n生成的文件:")
    print(f"  - 元素 JSON: elements/{page_name}.json")
    print(f"  - Page class: pages/{page_name}.py")
    print(f"  - Flow: flows/{module_name}_flow.py")
    print(f"  - Test: tests/{module_name}/test_{module_name}.py")
    print(f"\n执行测试:")
    print(f"  pytest tests/{module_name}/ -v")


def example_one_click():
    """示例 2: 一键执行"""
    print("\n" + "=" * 60)
    print("示例 2: 一键执行 AI Pipeline")
    print("=" * 60 + "\n")

    pipeline = AIPipeline()

    # 配置参数
    url = "http://vat.dev.dev.usaeu.com:8088"
    target = "登录表单区域"
    page_name = "login_page_auto"
    module_name = "login_auto"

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

    print(f"URL: {url}")
    print(f"目标区域: {target}")
    print(f"页面名称: {page_name}")
    print(f"模块名称: {module_name}")
    print()

    confirm = input("是否开始一键生成？(y/n): ").strip().lower()
    if confirm != "y":
        print("已取消")
        return

    try:
        print("\n正在执行完整流程，请稍候...")
        result = pipeline.run_all(
            url=url,
            target=target,
            test_cases=test_cases,
            page_name=page_name,
            module_name=module_name,
            use_auth=False,
            headless=True,
        )

        print("\n" + "=" * 60)
        print("✓ 一键生成完成！")
        print("=" * 60)
        print(f"\n生成的文件:")
        print(f"  - 元素 JSON: {result['elements_json_path']}")
        print(f"  - Page class: {result['page_class_path']}")
        print(f"  - Flow: {result['flow_path']}")
        print(f"  - Test: {result['test_path']}")
        print(f"\n执行测试:")
        print(f"  pytest tests/{module_name}/ -v")

    except Exception as e:
        print(f"\n✗ 一键生成失败: {e}")
        import traceback
        traceback.print_exc()


def show_status():
    """显示当前 Pipeline 状态"""
    print("\n" + "=" * 60)
    print("当前 AI Pipeline 状态")
    print("=" * 60 + "\n")

    pipeline = AIPipeline()
    status = pipeline.get_status()

    print(f"已生成的页面: {len(status['pages'])} 个")
    for page in status["pages"]:
        print(f"  - {page}")

    print(f"\n已生成的 Page class: {len(status['page_classes'])} 个")
    for page_class in status["page_classes"]:
        print(f"  - {page_class}")

    print(f"\n已生成的 Flow: {len(status['flows'])} 个")
    for flow in status["flows"]:
        print(f"  - {flow}")

    print(f"\n已生成的 Test 模块: {len(status['tests'])} 个")
    for test in status["tests"]:
        print(f"  - {test}")


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("AI 驱动 UI 自动化测试 - 快速开始")
    print("=" * 60)

    while True:
        print("\n请选择操作:")
        print("  1. 分步执行（推荐，每步可审阅）")
        print("  2. 一键执行（快速生成）")
        print("  3. 查看状态")
        print("  0. 退出")

        choice = input("\n请输入选项 (0-3): ").strip()

        if choice == "1":
            example_step_by_step()
        elif choice == "2":
            example_one_click()
        elif choice == "3":
            show_status()
        elif choice == "0":
            print("\n再见！")
            break
        else:
            print("\n无效选项，请重新输入")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n用户中断，退出程序")
    except Exception as e:
        print(f"\n程序异常: {e}")
        import traceback
        traceback.print_exc()
