# PR: AI 驱动 UI 自动化测试系统 - 概要设计

## 一、背景与动机

当前项目基于 Playwright + Pytest 构建了成熟的 UI 自动化框架，采用 **Page Object → Flow → Test** 三层架构。但所有元素定位、操作封装、测试流编写均为**纯人工编码**，存在以下痛点：

- **元素定位编写耗时**：每个新页面都需要人工审查 DOM、选择定位策略、编写 Page Object
- **操作封装重复劳动**：input/button/select 等元素的操作方法高度模板化
- **测试用例到代码的翻译成本**：自然语言的测试用例需要人工转化为 Flow + Test 代码
- **维护成本高**：页面变更时需人工同步修改定位和操作代码

**目标**：引入 AI 能力，实现 **"页面分析 → 元素定位 → 操作封装 → 测试流生成"** 的半自动化流水线，大幅降低 UI 自动化测试的编写和维护成本。

---

## 二、核心设计决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 页面分析方式 | Playwright 实时访问获取 DOM | 能获取真实渲染后的 DOM，比静态 HTML 更准确 |
| AI 能力接入 | Claude API (anthropic SDK) | 视觉理解 + 代码生成能力强 |
| 测试用例格式 | 自然语言描述 | 降低使用门槛，贴近手工测试人员的表达习惯 |
| 操作关键字形式 | 生成 Python class | 完全兼容现有 Page Object 架构，pytest 直接执行 |
| 执行流程 | 半自动（每步可审阅修改） | 保证质量可控，AI 生成结果需人工确认 |
| 登录态处理 | 支持 storage_state + AI 自主登录 | 覆盖已登录页面和需登录页面两种场景 |

---

## 三、整体流程

```
┌─────────────────────────────────────────────────────────────────────┐
│                     AI 驱动 UI 自动化 Pipeline                       │
│                                                                     │
│  Step 1    用户输入                                                   │
│            ├── 目标页面 URL                                           │
│            └── 需要定位的区域描述（如"登录表单区域"）                       │
│            ─────────────────────────────────────────────             │
│  Step 2    AI 页面分析                                                │
│            ├── Playwright 打开页面（支持 storage_state 登录态）          │
│            ├── 获取完整 DOM 结构                                       │
│            └── AI 识别目标区域的可交互元素，选择最优定位策略                 │
│            ⬇  [用户审阅/修改]                                         │
│  Step 3    生成元素定位 JSON                                           │
│            ├── 存储到 elements/{page_name}.json                       │
│            └── 按页面分组，每个元素包含 name/description/locator/tags     │
│            ⬇  [用户审阅/修改]                                         │
│  Step 4    AI 生成 Page Object Class                                  │
│            ├── 读取 JSON，为每个元素生成定位器方法 + 操作方法               │
│            └── 输出到 pages/{page_name}.py，继承 BasePage              │
│            ⬇  [用户审阅/修改]                                         │
│  Step 5    用户提供测试用例                                             │
│            └── 自然语言描述测试步骤和预期结果                              │
│            ─────────────────────────────────────────────             │
│  Step 6    AI 生成 Flow + Test                                        │
│            ├── 读取 Page class 方法列表 + 测试用例描述                    │
│            ├── 生成 flows/{module}_flow.py（继承 BaseFlow）             │
│            └── 生成 tests/{module}/test_{module}.py                   │
│            ⬇  [用户审阅/修改]                                         │
│  Step 7    Pytest 执行                                               │
│            └── pytest tests/{module}/ 生成 HTML 报告                   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 四、各步骤详细设计

### 4.1 页面元素分析（Step 1-2）

**输入**
```python
{
    "url": "http://vat.dev.dev.usaeu.com:8088",
    "target": "登录表单区域",
    "use_auth": True  # 是否使用 storage_state 登录态
}
```

**AI 分析过程**

1. Playwright 启动浏览器，按需加载 `storage_state.json` 进入已登录态
2. 访问目标 URL，等待页面稳定（networkidle）
3. 通过 `page.content()` 获取完整 DOM
4. 将 DOM + 用户描述的目标区域发送给 Claude API
5. AI 识别可交互元素（input/button/select/checkbox/link 等）
6. 为每个元素选择最优定位策略，优先级：

| 优先级 | 定位方式 | 适用场景 |
|--------|---------|---------|
| 1 | `get_by_role()` | 语义化元素（button, link, textbox 等） |
| 2 | `get_by_placeholder()` | 表单输入框 |
| 3 | `get_by_text()` | 有明确文案的元素 |
| 4 | `get_by_test_id()` | 前端约定的 data-testid |
| 5 | CSS 选择器 | class/id 明确的元素 |
| 6 | XPath | 以上都不适用时的兜底方案 |

**输出**：结构化的元素信息列表（JSON 格式）

---

### 4.2 元素定位 JSON 存储（Step 3）

**存储路径**：`elements/{page_name}.json`

**JSON Schema**
```json
{
  "page": "login_page",
  "description": "登录页面",
  "url": "http://vat.dev.dev.usaeu.com:8088",
  "elements": [
    {
      "name": "username_input",
      "description": "用户名输入框",
      "element_type": "input",
      "locator_type": "placeholder",
      "locator_value": "请输入账号",
      "locator_code": "page.get_by_placeholder('请输入账号')",
      "tags": ["form", "login"]
    },
    {
      "name": "password_input",
      "description": "密码输入框",
      "element_type": "input",
      "locator_type": "placeholder",
      "locator_value": "请输入密码",
      "locator_code": "page.get_by_placeholder('请输入密码')",
      "tags": ["form", "login"]
    },
    {
      "name": "login_button",
      "description": "登录按钮",
      "element_type": "button",
      "locator_type": "role",
      "locator_value": "button",
      "locator_code": "page.get_by_role('button', name='登录', exact=True)",
      "tags": ["form", "login", "submit"]
    }
  ]
}
```

**字段说明**

| 字段 | 类型 | 说明 |
|------|------|------|
| `name` | string | 元素唯一标识，snake_case 命名 |
| `description` | string | 元素的中文描述 |
| `element_type` | enum | input / button / select / checkbox / radio / link / text / table |
| `locator_type` | enum | placeholder / role / text / test_id / css / xpath |
| `locator_value` | string | 定位器的值 |
| `locator_code` | string | 完整的 Playwright 定位器代码 |
| `tags` | string[] | 标签分类，用于按模块筛选 |

**设计考量**
- 每个页面独立一个 JSON 文件，便于版本管理和人工修改
- `locator_code` 字段可直接用于代码生成，减少 AI 重复推理
- `tags` 支持后续按模块批量筛选和管理

---

### 4.3 Page Object Class 生成（Step 4）

**AI 读取**：`elements/{page_name}.json` + 当前项目 `BasePage` 代码

**元素类型 → 操作方法映射规则**

| element_type | 生成的私有定位器 | 生成的公开操作方法 |
|-------------|----------------|-----------------|
| `input` | `_{name}() -> Locator` | `fill_{name}(value)`, `clear_{name}()`, `get_{name}_value() -> str` |
| `button` | `_{name}() -> Locator` | `click_{name}()`, `is_{name}_visible() -> bool` |
| `select` | `_{name}() -> Locator` | `select_{name}_by_text(text)`, `select_{name}_by_value(value)`, `get_{name}_options() -> list` |
| `checkbox` | `_{name}() -> Locator` | `check_{name}()`, `uncheck_{name}()`, `is_{name}_checked() -> bool` |
| `radio` | `_{name}() -> Locator` | `select_{name}()`, `is_{name}_selected() -> bool` |
| `link` | `_{name}() -> Locator` | `click_{name}()`, `get_{name}_href() -> str` |
| `text` | `_{name}() -> Locator` | `get_{name}_text() -> str`, `is_{name}_contains_text(text) -> bool` |
| `table` | `_{name}() -> Locator` | `get_{name}_row_count() -> int`, `get_{name}_cell_text(row, col) -> str` |

**生成代码示例**（基于 login_page 的 JSON）

```python
# pages/login_page.py
# -*- coding: utf-8 -*-
from playwright.sync_api import Locator
from framework.core.base_page import BasePage
from framework.core.config_loader import get_config


class LoginPage(BasePage):

    def __init__(self, page):
        super().__init__(page)
        config = get_config()
        app_cfg = config.get("app", {})
        base_url = app_cfg.get("base_url", "").rstrip("/")
        login_path = (app_cfg.get("login_path") or "").strip()
        self._url = base_url if not login_path else f"{base_url}/{login_path.lstrip('/')}"

    def open(self):
        self.page.goto(self._url, wait_until="load")

    # ===== 定位器 =====

    def _username_input(self) -> Locator:
        return self.page.get_by_placeholder("请输入账号")

    def _password_input(self) -> Locator:
        return self.page.get_by_placeholder("请输入密码")

    def _login_button(self) -> Locator:
        return self.page.get_by_role("button", name="登录", exact=True)

    # ===== 操作方法 =====

    def fill_username(self, value: str):
        self._username_input().fill(value)

    def clear_username(self):
        self._username_input().clear()

    def get_username_value(self) -> str:
        return self._username_input().input_value()

    def fill_password(self, value: str):
        self._password_input().fill(value)

    def clear_password(self):
        self._password_input().clear()

    def get_password_value(self) -> str:
        return self._password_input().input_value()

    def click_login(self):
        self._login_button().click()

    def is_login_visible(self) -> bool:
        return self._login_button().is_visible()
```

---

### 4.4 测试用例输入（Step 5）

**格式**：自然语言，支持中英文

**输入方式**：文本文件或直接粘贴

**示例**
```
【登录成功】
前置条件：已配置有效账号密码
步骤：
1. 打开登录页面
2. 在用户名输入框输入 guang
3. 在密码输入框输入 Aa123456
4. 点击登录按钮
5. 等待页面加载完成
预期结果：
- 页面跳转到首页
- 页面显示用户信息

【密码错误】
步骤：
1. 打开登录页面
2. 输入用户名 guang
3. 输入密码 wrong_password
4. 点击登录按钮
预期结果：
- 页面显示"账号或密码错误"的错误提示

【用户名为空】
步骤：
1. 打开登录页面
2. 不输入用户名
3. 输入密码 Aa123456
4. 点击登录按钮
预期结果：
- 页面显示"请输入账号"的校验提示
```

---

### 4.5 Flow + Test 代码生成（Step 6）

**AI 上下文输入**
1. Page class 的公开方法列表（从 Step 4 生成的代码中提取）
2. 用户提供的自然语言测试用例
3. BaseFlow 的 step/wait_page_stable 模式
4. 项目现有的 conftest.py fixtures（page, auth_page）

**生成内容**

**flows/{module}_flow.py**
```python
# flows/login_flow.py
from playwright.sync_api import Page
from framework.core.base_flow import BaseFlow
from pages.login_page import LoginPage


class LoginFlow(BaseFlow):

    def __init__(self, page: Page):
        super().__init__(page)
        self.login_page = LoginPage(page)

    def login(self, username: str, password: str):
        self.step("打开登录页面")
        self.login_page.open()
        self.step(f"输入用户名: {username}")
        self.login_page.fill_username(username)
        self.step(f"输入密码: {'*' * len(password)}")
        self.login_page.fill_password(password)
        self.step("点击登录按钮")
        self.login_page.click_login()
        self.wait_page_stable(state="networkidle")

    def login_should_fail(self, username: str, password: str, expected_error: str):
        self.login(username, password)
```

**tests/{module}/test_{module}.py**
```python
# tests/login/test_login.py
import pytest
from playwright.sync_api import Page
from flows.login_flow import LoginFlow
from pages.login_page import LoginPage


class TestLogin:

    def test_login_success(self, page: Page):
        flow = LoginFlow(page)
        flow.login("guang", "Aa123456")
        login_page = LoginPage(page)
        assert login_page.is_logged_in(), "登录后应看到用户信息"

    @pytest.mark.parametrize("username,password,expected_error", [
        ("guang", "wrong_password", "账号或密码错误"),
        ("", "Aa123456", "请输入账号"),
    ])
    def test_login_failure(self, page: Page, username, password, expected_error):
        flow = LoginFlow(page)
        flow.login(username, password)
        login_page = LoginPage(page)
        # 验证错误提示
```

---

## 五、新增文件结构

```
ui-automation-playwright/
├── ai_engine/                          # [新增] AI 引擎核心模块
│   ├── __init__.py
│   ├── ai_client.py                    # Claude API 封装（调用、重试、token 统计）
│   ├── page_analyzer.py                # 页面元素分析器（Playwright 获取 DOM + AI 分析）
│   ├── element_generator.py            # 元素定位 JSON 生成与存储
│   ├── page_class_generator.py         # Page Object Python class 代码生成
│   ├── flow_generator.py               # Flow + Test 代码生成
│   └── prompts/                        # AI Prompt 模板
│       ├── analyze_page.md             # 页面元素分析 prompt
│       ├── generate_page_class.md      # Page class 生成 prompt
│       └── generate_flow.md            # Flow/Test 生成 prompt
├── elements/                           # [新增] 元素定位 JSON 存储目录
│   └── login_page.json                 # 登录页元素定位
├── ai_pipeline.py                      # [新增] 主入口：串联半自动流程
├── configs/
│   ├── config.yaml                     # [修改] 新增 ai 相关配置
│   └── ...
├── framework/                          # [不变] 现有框架层
├── pages/                              # [扩展] AI 生成的 Page Object 会输出到这里
├── flows/                              # [扩展] AI 生成的 Flow 会输出到这里
├── tests/                              # [扩展] AI 生成的 Test 会输出到这里
└── requirements.txt                    # [修改] 新增 anthropic 依赖
```

---

## 六、关键模块职责

### 6.1 ai_client.py - AI 客户端封装

```python
class AIClient:
    """Claude API 封装，统一管理调用、重试、token 统计"""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6-20250514")
    def analyze_page(self, dom_content: str, target: str) -> dict       # 分析页面元素
    def generate_page_class(self, elements_json: dict) -> str           # 生成 Page class 代码
    def generate_flow_and_tests(self, page_class: str, test_cases: str) -> str  # 生成 Flow + Test
```

### 6.2 page_analyzer.py - 页面元素分析器

```python
class PageAnalyzer:
    """通过 Playwright 访问页面，获取 DOM，调用 AI 分析元素"""

    def __init__(self, ai_client: AIClient)
    def analyze(self, url: str, target: str, use_auth: bool = False) -> dict
    def _get_page_dom(self, url: str, use_auth: bool) -> str            # 内部：Playwright 获取 DOM
    def _extract_interactive_elements(self, dom: str, target: str) -> dict  # 内部：AI 提取元素
```

### 6.3 element_generator.py - 元素 JSON 生成器

```python
class ElementGenerator:
    """将 AI 分析结果转换为标准 JSON 并存储"""

    def generate(self, analysis_result: dict, page_name: str) -> Path    # 生成并存储 JSON
    def load(self, page_name: str) -> dict                               # 加载已有 JSON
    def validate(self, json_data: dict) -> bool                          # 校验 JSON 格式
```

### 6.4 page_class_generator.py - Page class 生成器

```python
class PageClassGenerator:
    """读取元素 JSON，调用 AI 生成 Page Object Python class"""

    def generate(self, elements_json: dict) -> str                       # 生成代码字符串
    def save(self, code: str, page_name: str) -> Path                    # 保存到 pages/ 目录
```

### 6.5 flow_generator.py - Flow 生成器

```python
class FlowGenerator:
    """读取 Page class + 测试用例，调用 AI 生成 Flow + Test 代码"""

    def generate_flow(self, page_class_code: str, page_name: str) -> str
    def generate_tests(self, flow_code: str, test_cases: str, module_name: str) -> str
    def save(self, flow_code: str, test_code: str, module_name: str) -> tuple[Path, Path]
```

### 6.6 ai_pipeline.py - 主流程编排

```python
class AIPipeline:
    """串联整个半自动流程，每步返回结果供用户审阅"""

    def step1_analyze_page(self, url, target, use_auth=False) -> dict
    def step2_generate_elements(self, analysis_result, page_name) -> Path
    def step3_generate_page_class(self, page_name) -> str
    def step4_generate_flow(self, page_name, test_cases, module_name) -> tuple[str, str]

    # 一键执行（跳过审阅，用于信任度高的场景）
    def run_all(self, url, target, test_cases, page_name, module_name) -> dict
```

---

## 七、配置变更

**configs/config.yaml 新增**
```yaml
# AI 引擎配置
ai:
  provider: "claude"
  model: "claude-sonnet-4-6-20250514"
  api_key: ""  # 建议通过环境变量 ANTHROPIC_API_KEY 设置
  max_tokens: 4096
  temperature: 0.1  # 代码生成用低温度，保证确定性
```

**requirements.txt 新增**
```
anthropic>=0.40.0
```

---

## 八、Prompt 设计要点

### 8.1 页面分析 Prompt（analyze_page.md）

核心约束：
- 明确告知 AI 目标区域的描述
- 提供 DOM 片段（可能很长，需要做预处理精简）
- 要求输出符合 Step 3 定义的 JSON Schema
- 指定定位策略优先级：role > placeholder > text > test_id > css > xpath
- 要求每个元素给出 element_type 分类（input/button/select/checkbox/radio/link/text/table）

### 8.2 Page class 生成 Prompt（generate_page_class.md）

核心约束：
- 提供完整的 BasePage 基类代码作为上下文
- 提供元素 JSON
- 要求遵循项目现有的代码风格（中文注释、方法命名规范）
- 要求为每个元素生成私有定位器 + 对应的公开操作方法
- 包含 open() 方法的 URL 拼接逻辑

### 8.3 Flow 生成 Prompt（generate_flow.md）

核心约束：
- 提供 BaseFlow 基类代码
- 提供生成的 Page class 代码
- 提供自然语言测试用例
- 要求 Flow 层只做操作编排，不做断言
- 要求 Test 层使用 pytest 风格，通过 fixture 获取 page
- 断言逻辑从测试用例的"预期结果"中提取

---

## 九、与现有项目的集成

| 方面 | 说明 |
|------|------|
| **BasePage** | AI 生成的 Page class 继承现有 BasePage，复用 open/click/fill/get_text/is_visible |
| **BaseFlow** | AI 生成的 Flow 继承现有 BaseFlow，复用 step/wait_page_stable |
| **Fixtures** | 直接使用 conftest.py 中的 page / auth_page fixture |
| **Config** | 复用 config_loader，新增 ai 配置节 |
| **Logger** | 复用 loguru logger，AI 引擎日志统一输出 |
| **报告** | 生成的测试与现有报告机制无缝集成 |
| **CI/CD** | 生成的测试可直接接入现有 Jenkinsfile |

---

## 十、使用示例

```python
from ai_engine.ai_pipeline import AIPipeline

pipeline = AIPipeline()

# Step 1: 分析页面
result = pipeline.step1_analyze_page(
    url="http://vat.dev.dev.usaeu.com:8088",
    target="登录表单区域",
    use_auth=False
)
# 用户审阅 result，可修改后继续

# Step 2: 生成元素 JSON
json_path = pipeline.step2_generate_elements(result, "login_page")

# Step 3: 生成 Page class
page_code = pipeline.step3_generate_page_class("login_page")

# Step 4: 生成 Flow + Test
test_cases = """
【登录成功】
1. 打开登录页面
2. 输入用户名 guang
3. 输入密码 Aa123456
4. 点击登录按钮
5. 验证登录成功
"""
flow_code, test_code = pipeline.step4_generate_flow("login_page", test_cases, "login")
```

---

## 十一、验证计划

| 阶段 | 验证内容 | 方法 |
|------|---------|------|
| AI 分析准确性 | 元素定位是否正确命中目标元素 | 用现有 login_page 的 DOM 测试，对比人工编写的定位 |
| JSON 生成质量 | JSON 格式是否规范、字段是否完整 | schema 校验 + 人工审阅 |
| Page class 可用性 | 生成的代码能否直接被 pytest 导入和使用 | `python -c "from pages.login_page import LoginPage"` |
| Flow + Test 可执行性 | 生成的测试能否通过 pytest 执行 | `pytest tests/login/ -v` |
| 端到端回归 | 全流程从 URL 输入到测试执行 | 按 Step 1-7 完整走一遍登录场景 |

---

## 十二、后续演进方向

1. **增量更新**：页面变更时，AI 只更新变化的元素，保留人工调整
2. **批量分析**：支持一次分析多个页面，自动生成完整模块的 Page/Flow/Test
3. **测试用例来源扩展**：支持从 Excel、测试管理平台自动导入用例
4. **AI 自愈定位**：测试执行失败时，AI 自动尝试修复失效的元素定位
5. **视觉辅助分析**：结合截图 + DOM 双重信息提高分析准确性
