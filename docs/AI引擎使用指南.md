# AI 引擎使用指南

## 概述

AI 引擎提供了从页面分析到测试代码生成的半自动化流程，大幅降低 UI 自动化测试的编写成本。

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

设置环境变量：

```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

或在 `configs/config.yaml` 中配置：

```yaml
ai:
  api_key: "your-api-key-here"
```

### 3. 运行示例

```bash
python ai_pipeline.py
```

## 使用方式

### 方式一：分步执行（推荐）

每一步都可以审阅和修改结果，确保质量可控。

```python
from ai_pipeline import AIPipeline

pipeline = AIPipeline()

# Step 1: 分析页面元素
analysis_result = pipeline.step1_analyze_page(
    url="http://example.com/login",
    target="登录表单区域",
    use_auth=False,  # 是否使用已登录态
    headless=True,   # 是否无头模式
)

# 审阅 analysis_result，可以手动修改元素定位
print(f"识别到 {len(analysis_result['elements'])} 个元素")

# Step 2: 生成元素定位 JSON
json_path = pipeline.step2_generate_elements(analysis_result, "login_page")
print(f"JSON 已保存: {json_path}")

# 可以手动编辑 elements/login_page.json 调整定位策略

# Step 3: 生成 Page Object class
page_code, page_path = pipeline.step3_generate_page_class("login_page")
print(f"Page class 已保存: {page_path}")

# 可以手动编辑 pages/login_page.py 调整代码

# Step 4: 生成 Flow + Test
test_cases = """
【登录成功】
1. 打开登录页面
2. 输入用户名 admin
3. 输入密码 password123
4. 点击登录按钮
5. 验证登录成功

【密码错误】
1. 打开登录页面
2. 输入用户名 admin
3. 输入密码 wrong_password
4. 点击登录按钮
5. 验证显示"密码错误"提示
"""

result, (flow_path, test_path) = pipeline.step4_generate_flow(
    page_name="login_page",
    test_cases=test_cases,
    module_name="login"
)

print(f"Flow 已保存: {flow_path}")
print(f"Test 已保存: {test_path}")

# Step 5: 执行测试
# pytest tests/login/
```

### 方式二：一键执行

适合信任度高的场景，跳过中间审阅步骤。

```python
from ai_pipeline import AIPipeline

pipeline = AIPipeline()

result = pipeline.run_all(
    url="http://example.com/login",
    target="登录表单区域",
    test_cases="""
【登录成功】
1. 打开登录页面
2. 输入用户名 admin
3. 输入密码 password123
4. 点击登录按钮
5. 验证登录成功
""",
    page_name="login_page",
    module_name="login",
    use_auth=False,
    headless=True,
)

print("生成完成！")
print(f"Page class: {result['page_class_path']}")
print(f"Flow: {result['flow_path']}")
print(f"Test: {result['test_path']}")

# 执行测试
# pytest tests/login/
```

## 目录结构

```
├── ai_engine/                    # AI 引擎核心模块
│   ├── ai_client.py              # Claude API 封装
│   ├── page_analyzer.py          # 页面元素分析器
│   ├── element_generator.py      # 元素 JSON 生成器
│   ├── page_class_generator.py   # Page class 生成器
│   ├── flow_generator.py         # Flow/Test 生成器
│   └── prompts/                  # AI Prompt 模板
│       ├── analyze_page.md
│       ├── generate_page_class.md
│       └── generate_flow.md
├── elements/                     # 元素定位 JSON 存储
│   └── login_page.json
├── pages/                        # 生成的 Page Object
│   └── login_page.py
├── flows/                        # 生成的 Flow
│   └── login_flow.py
├── tests/                        # 生成的 Test
│   └── login/
│       └── test_login.py
└── ai_pipeline.py                # 主入口
```

## 元素定位 JSON 格式

```json
{
  "page": "login_page",
  "description": "登录页面",
  "url": "http://example.com/login",
  "elements": [
    {
      "name": "username_input",
      "description": "用户名输入框",
      "element_type": "input",
      "locator_type": "placeholder",
      "locator_value": "请输入账号",
      "locator_code": "page.get_by_placeholder('请输入账号')",
      "tags": ["form", "login"]
    }
  ]
}
```

### 支持的元素类型

| element_type | 生成的操作方法 |
|-------------|--------------|
| `input` | `fill_{name}()`, `clear_{name}()`, `get_{name}_value()` |
| `button` | `click_{name}()`, `is_{name}_visible()` |
| `select` | `select_{name}_by_text()`, `get_{name}_options()` |
| `checkbox` | `check_{name}()`, `uncheck_{name}()`, `is_{name}_checked()` |
| `radio` | `select_{name}()`, `is_{name}_selected()` |
| `link` | `click_{name}()`, `get_{name}_href()` |
| `text` | `get_{name}_text()`, `is_{name}_contains_text()` |
| `table` | `get_{name}_row_count()`, `get_{name}_cell_text()` |

### 定位策略优先级

1. **get_by_role()** - 语义化元素（button, link, textbox 等）
2. **get_by_placeholder()** - 表单输入框
3. **get_by_text()** - 有明确文案的元素
4. **get_by_test_id()** - data-testid 属性
5. **CSS 选择器** - class/id 明确的元素
6. **XPath** - 兜底方案

## 测试用例格式

使用自然语言描述测试步骤和预期结果：

```
【测试场景名称】
前置条件：（可选）
步骤：
1. 第一步操作
2. 第二步操作
3. ...
预期结果：
- 预期结果1
- 预期结果2
```

示例：

```
【登录成功】
前置条件：已配置有效账号密码
步骤：
1. 打开登录页面
2. 输入用户名 admin
3. 输入密码 password123
4. 点击登录按钮
5. 等待页面加载完成
预期结果：
- 页面跳转到首页
- 显示用户信息
- 显示"登录成功"提示

【密码错误】
步骤：
1. 打开登录页面
2. 输入用户名 admin
3. 输入密码 wrong_password
4. 点击登录按钮
预期结果：
- 页面显示"密码错误"提示
- 不跳转页面
```

## 手动调整

### 调整元素定位

编辑 `elements/{page_name}.json`：

```python
from ai_engine.element_generator import ElementGenerator

generator = ElementGenerator()

# 更新元素
generator.update_element(
    page_name="login_page",
    element_name="username_input",
    updates={"locator_code": "page.locator('#username')"}
)

# 添加元素
generator.add_element(
    page_name="login_page",
    element={
        "name": "remember_me",
        "description": "记住我复选框",
        "element_type": "checkbox",
        "locator_type": "test_id",
        "locator_value": "remember-me",
        "locator_code": "page.get_by_test_id('remember-me')",
        "tags": ["form", "login"]
    }
)

# 删除元素
generator.remove_element("login_page", "remember_me")
```

### 调整 Page class

直接编辑 `pages/{page_name}.py` 文件，添加自定义方法或修改生成的方法。

### 调整 Flow

直接编辑 `flows/{module_name}_flow.py` 文件，调整业务流程逻辑。

### 调整 Test

直接编辑 `tests/{module_name}/test_{module_name}.py` 文件，调整断言逻辑或添加新用例。

## 使用已登录态

如果页面需要登录才能访问，可以使用 `storage_state` 机制：

```bash
# 1. 生成登录态
python tools/generate_storage_state.py

# 2. 使用登录态分析页面
pipeline.step1_analyze_page(
    url="http://example.com/dashboard",
    target="仪表盘区域",
    use_auth=True  # 使用 artifacts/storage_state.json
)
```

## 查看状态

```python
from ai_pipeline import AIPipeline

pipeline = AIPipeline()
status = pipeline.get_status()

print(f"已生成的页面: {status['pages']}")
print(f"已生成的 Page class: {status['page_classes']}")
print(f"已生成的 Flow: {status['flows']}")
print(f"已生成的 Test: {status['tests']}")
```

## 清理文件

```python
from ai_pipeline import AIPipeline

pipeline = AIPipeline()

# 清理页面相关文件（元素 JSON + Page class）
pipeline.cleanup_page("login_page")

# 清理模块相关文件（Flow + Test）
pipeline.cleanup_module("login")
```

## 常见问题

### 1. API Key 配置错误

**错误信息：** `Claude API Key 未配置`

**解决方法：** 设置环境变量 `ANTHROPIC_API_KEY` 或在 `configs/config.yaml` 中配置 `ai.api_key`

### 2. 页面加载超时

**错误信息：** `Timeout 30000ms exceeded`

**解决方法：** 检查 URL 是否正确，网络是否通畅，或者页面是否需要登录态

### 3. AI 返回的 JSON 格式错误

**错误信息：** `AI 返回的 JSON 格式错误`

**解决方法：** 
- 检查 DOM 内容是否过大（可能被截断）
- 检查目标区域描述是否清晰
- 查看日志中的原始返回内容，手动修复 JSON

### 4. 生成的代码无法执行

**解决方法：**
- 检查生成的代码是否有语法错误
- 手动调整代码中的导入语句或方法调用
- 参考现有的 `pages/login_page.py` 和 `flows/login_flow.py` 代码风格

### 5. 元素定位不准确

**解决方法：**
- 手动编辑 `elements/{page_name}.json` 调整定位策略
- 重新生成 Page class：`pipeline.step3_generate_page_class(page_name)`

## 最佳实践

1. **分步执行优于一键执行**：每步审阅结果，确保质量
2. **先测试后批量**：先用一个简单页面测试流程，再批量生成
3. **保留人工调整**：AI 生成的代码可以作为基础，人工优化后更稳定
4. **版本控制**：将生成的代码纳入 Git 管理，便于回滚和对比
5. **定期更新**：页面变更后，重新运行 Step 1-3 更新元素定位

## 技术支持

如有问题，请查看：
- 详细设计文档：`docs/PR-AI驱动UI自动化测试系统.md`
- 日志文件：`reports/logs/`
- 项目 README：`README.md`
