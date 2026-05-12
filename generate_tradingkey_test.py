#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TradingKey 登录功能自动化测试生成

目标：分析 https://www.tradingkey.com/ 首页的登录功能
测试账号：jackyang6666@gmail.com
测试密码：Aaa123456
"""

import sys
import os
from pathlib import Path

# 检测是否非交互模式（命令行传 --auto 或无 stdin）
AUTO_MODE = "--auto" in sys.argv or not sys.stdin.isatty()

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print("=" * 80)
print("TradingKey 登录功能 - AI 自动化测试生成")
print("=" * 80)

# 检查 API Key（根据 config.yaml 中的 provider 自动选择环境变量）
from framework.core.config_loader import get_config
_cfg = get_config()
_provider = _cfg.get("ai", {}).get("provider", "deepseek")  # 默认使用 deepseek
_env_key_name = "DEEPSEEK_API_KEY" if _provider == "deepseek" else "ANTHROPIC_API_KEY"

api_key = os.getenv(_env_key_name)
if not api_key:
    api_key = _cfg.get("ai", {}).get("api_key", "")
if not api_key:
    print(f"\n⚠️  未检测到 {_env_key_name} 环境变量，且 config.yaml 中 ai.api_key 为空")
    print(f"\n请先配置 API Key:")
    print(f"  export {_env_key_name}='your-api-key-here'")
    print("\n或者在运行时提供:")
    api_key = input(f"\n请输入 {_provider} API Key (或按回车退出): ").strip()
    if not api_key:
        print("\n已取消")
        sys.exit(0)
    os.environ[_env_key_name] = api_key
elif AUTO_MODE and not api_key:
    api_key = _cfg.get("ai", {}).get("api_key", "")
    if not api_key:
        print(f"\n✗ 无法在非交互模式下获取 API Key，请设置环境变量 {_env_key_name}")
        sys.exit(1)

print(f"\n✓ API Key 已配置 (provider: {_provider})")

# 导入 AI Pipeline
try:
    from ai_pipeline import AIPipeline
    print("✓ AI Pipeline 模块加载成功")
except Exception as e:
    print(f"\n✗ 模块加载失败: {e}")
    sys.exit(1)

# 配置参数
url = "https://www.tradingkey.com/"
target = "登录功能区域，包括邮箱输入框、密码输入框、登录按钮"
page_name = "tradingkey_login_page"
module_name = "tradingkey_login"

test_cases = """
【登录成功】
前置条件：使用有效的测试账号
步骤：
1. 打开 TradingKey 首页
2. 找到登录区域
3. 在邮箱输入框中输入 jackyang6666@gmail.com
4. 在密码输入框中输入 Aaa123456
5. 点击登录按钮
6. 等待页面加载完成
预期结果：
- 登录成功，页面跳转或显示登录成功状态
- 显示用户信息或用户名
- 不显示登录表单

【登录失败 - 密码错误】
步骤：
1. 打开 TradingKey 首页
2. 在邮箱输入框中输入 jackyang6666@gmail.com
3. 在密码输入框中输入 WrongPassword123
4. 点击登录按钮
预期结果：
- 显示密码错误提示
- 不跳转页面
- 登录表单仍然可见

【登录失败 - 邮箱格式错误】
步骤：
1. 打开 TradingKey 首页
2. 在邮箱输入框中输入 invalid-email
3. 在密码输入框中输入 Aaa123456
4. 点击登录按钮
预期结果：
- 显示邮箱格式错误提示
- 不发送登录请求
"""

print("\n" + "=" * 80)
print("任务配置")
print("=" * 80)
print(f"目标网站: {url}")
print(f"分析目标: {target}")
print(f"页面名称: {page_name}")
print(f"模块名称: {module_name}")
print(f"测试账号: jackyang6666@gmail.com")
print(f"测试密码: Aaa123456")

# 创建 Pipeline
try:
    pipeline = AIPipeline()
    print("\n✓ AI Pipeline 初始化成功")
except Exception as e:
    print(f"\n✗ Pipeline 初始化失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 询问执行方式
print("\n" + "=" * 80)
print("执行方式选择")
print("=" * 80)
print("1. 分步执行（推荐，每步可审阅）")
print("2. 一键执行（快速生成）")

choice = input("\n请选择 (1/2，默认 1): ").strip() or "1"

if choice == "2":
    # 一键执行
    print("\n" + "=" * 80)
    print("开始一键执行...")
    print("=" * 80)

    try:
        result = pipeline.run_all(
            url=url,
            target=target,
            test_cases=test_cases,
            page_name=page_name,
            module_name=module_name,
            use_auth=False,
            headless=True,
        )

        print("\n" + "=" * 80)
        print("✓ 一键生成完成！")
        print("=" * 80)
        print(f"\n生成的文件:")
        print(f"  - 元素 JSON: {result['elements_json_path']}")
        print(f"  - Page class: {result['page_class_path']}")
        print(f"  - Flow: {result['flow_path']}")
        print(f"  - Test: {result['test_path']}")

    except Exception as e:
        print(f"\n✗ 一键生成失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

else:
    # 分步执行
    print("\n" + "=" * 80)
    print("Step 1: 分析页面元素")
    print("=" * 80)
    print(f"正在访问 {url} 并分析登录区域...")

    try:
        analysis_result = pipeline.step1_analyze_page(
            url=url,
            target=target,
            use_auth=False,
            headless=True,
        )

        print(f"\n✓ 页面分析完成！")
        print(f"识别到 {len(analysis_result.get('elements', []))} 个元素:")
        for element in analysis_result.get("elements", []):
            print(f"  - {element['name']}: {element['description']} ({element['element_type']})")

        # 询问是否继续
        confirm = input("\n是否继续生成元素 JSON？(y/n，默认 y): ").strip().lower()
        if confirm and confirm != "y":
            print("已取消")
            sys.exit(0)

    except Exception as e:
        print(f"\n✗ 页面分析失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # Step 2: 生成元素 JSON
    print("\n" + "=" * 80)
    print("Step 2: 生成元素定位 JSON")
    print("=" * 80)

    try:
        json_path = pipeline.step2_generate_elements(analysis_result, page_name)
        print(f"\n✓ 元素 JSON 已保存: {json_path}")
        print(f"  可以手动编辑 {json_path} 调整元素定位")

        confirm = input("\n是否继续生成 Page class？(y/n，默认 y): ").strip().lower()
        if confirm and confirm != "y":
            print("已取消")
            sys.exit(0)

    except Exception as e:
        print(f"\n✗ JSON 生成失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # Step 3: 生成 Page class
    print("\n" + "=" * 80)
    print("Step 3: 生成 Page Object class")
    print("=" * 80)

    try:
        page_code, page_path = pipeline.step3_generate_page_class(page_name)
        print(f"\n✓ Page class 已保存: {page_path}")
        print(f"  可以手动编辑 {page_path} 调整代码")

        confirm = input("\n是否继续生成 Flow + Test？(y/n，默认 y): ").strip().lower()
        if confirm and confirm != "y":
            print("已取消")
            sys.exit(0)

    except Exception as e:
        print(f"\n✗ Page class 生成失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # Step 4: 生成 Flow + Test
    print("\n" + "=" * 80)
    print("Step 4: 生成 Flow 和 Test 代码")
    print("=" * 80)

    try:
        result, (flow_path, test_path) = pipeline.step4_generate_flow(
            page_name, test_cases, module_name
        )

        print(f"\n✓ Flow 已保存: {flow_path}")
        print(f"✓ Test 已保存: {test_path}")

    except Exception as e:
        print(f"\n✗ Flow/Test 生成失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

# 完成
print("\n" + "=" * 80)
print("✓ 所有步骤完成！")
print("=" * 80)

print(f"\n生成的文件:")
print(f"  - 元素 JSON: elements/{page_name}.json")
print(f"  - Page class: pages/{page_name}.py")
print(f"  - Flow: flows/{module_name}_flow.py")
print(f"  - Test: tests/{module_name}/test_{module_name}.py")

print(f"\n执行测试:")
print(f"  python3 -m pytest tests/{module_name}/ -v")

print(f"\n或使用 Playwright 安装浏览器后执行:")
print(f"  python3 -m playwright install chromium")
print(f"  python3 -m pytest tests/{module_name}/ -v")

print("\n" + "=" * 80)
print("提示：")
print("1. 生成的代码可能需要根据实际页面结构微调")
print("2. 建议先手动访问网站确认登录流程")
print("3. 如果元素定位不准确，可以编辑 elements/*.json 文件")
print("4. 测试账号密码已硬编码在测试用例中，注意安全")
print("=" * 80)
