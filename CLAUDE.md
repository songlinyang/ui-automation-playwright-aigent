# CLAUDE.md

## Project Overview

Playwright + Python UI 自动化测试项目，测试 TradingKey 网站。

## Architecture

```
tests/              # 测试用例（pytest）
  tradingkey_login/
flows/              # 业务流程层（继承 BaseFlow）
pages/              # Page Object 层（继承 BasePage）
framework/
  core/             # 基类：BasePage、BaseFlow、ConfigLoader、Logger
  fixtures/         # pytest fixtures：browser、page、auth_page
configs/            # YAML 配置（config.yaml / config_dev / config_test）
elements/           # AI Pipeline 生成的元素定位 JSON（供 generate_tradingkey_test.py 使用）
ai_pipeline.py      # AI 分析 + 生成 Page/Flow/Test 的管道模块
```

## Design Patterns

- **Page Object Model**: pages/ 定位器和操作，flows/ 编排业务步骤，tests/ 断言验证
- **Fixture 注入**: `page` fixture 自动管理 browser/context/tracing 生命周期
- **失败自动截图**: conftest.py hook 在用例失败时截图 + 导出 trace

## Running Tests

```bash
pytest                                    # 全部用例
pytest tests/tradingkey_login/            # 指定模块
pytest -k test_login_success              # 指定用例
UI_HEADLESS=true pytest                   # CI 无头模式
```

## AI 生成测试（generate_tradingkey_test.py）

用于通过 Claude API 分析页面并自动生成 Page Object / Flow / Test 代码：

```bash
python3 generate_tradingkey_test.py
```

- 会自动访问目标 URL、分析 DOM 结构、提取元素定位器
- 生成文件：elements/*.json（元素定位）、pages/*.py、flows/*_flow.py、tests/*/test_*.py
- 生成的代码依赖 CLAUDE.md 中的元素定位知识，请保持本文档与实际页面同步

## TradingKey 页面元素定位

### ⚠️ 登录弹窗结构（重要）

登录弹窗使用 **单表单布局**，邮箱和密码在同一个表单中同时可见，不再需要点击 "Next" 分步提交。

弹窗的 CSS 类名哈希值可能随版本变化，建议优先使用以下稳定的定位方式。

### Header 导航栏
- **Log in 链接**: `get_by_role("banner").get_by_text("Log in")`
- **Start for free 按钮**: `get_by_text("Start for free", exact=True)`

### 登录弹窗（点击 Header "Log in" 后弹出）
- **容器（动态哈希类）**: `[class*="modal"]:visible`（包含 `.modal-bd2188d1` 等哈希类）
- **邮箱输入框**: `get_by_placeholder("Please enter your email address.")`
- **密码输入框**: `get_by_placeholder("Password", exact=True)`
  - ⚠️ 占位符文本是 `"Password"`，不是 `"Enter your password"`
- **登录按钮**: `locator('button:has-text("Log In"):visible')`
  - ⚠️ 按钮文本是 `"Log In"`（In 大写），不是 `"Log in"`
- **免费注册按钮**: `get_by_text("Start for free", exact=True)`

### KeyAI 对话框（旧版，已弃用）
- **容器**: `.login-b054f073`（已失效，当前登录弹窗改为 `.modal-*`）
- 不再需要 force click，标准 `.click()` 即可

### 第三方登录（弹窗内）
- Continue with Google / Apple / Facebook

## 🔍 问题诊断记录

### 2026/05/11 - 密码输入框无法定位

**现象**: 能正常定位到邮箱输入框，点击 Next 后无法定位密码输入框，流程失败。

**根因分析**:
1. 通过 `page.locator('input:visible')` 遍历所有可见 input，发现登录弹窗中 **邮箱和密码输入框在同一表单中同时可见**，不是多步表单
2. 密码输入框的 `placeholder` 从 `"Enter your password"` 改为 `"Password"`
3. "Next" 按钮在当前版本不再需要，邮箱输入框后直接填写密码即可登录
4. 登录按钮文本从 `"Log in"` 改为 `"Log In"`

**修复方案**:
1. 密码 locator 从 `get_by_placeholder("Enter your password")` 改为 `get_by_placeholder("Password", exact=True)`
2. 登录按钮 locator 从 `get_by_role("button", name="Log in", exact=True)` 改为 `locator('button:has-text("Log In"):visible')`
3. Flow 层移除 "点击 Next" 和 "等待密码框出现" 两个步骤，改为直接填写密码

**教训**: TradingKey 的登录 UI 可能会随版本变化（多步表单 → 单表单），依赖 AI Pipeline 生成元素定位时，**必须验证生成的 locator 在实际页面上是否有效**，不要盲目相信 AI 返回的 placeholder 文本。

## Key Conventions

- 所有 locator 用 `:visible` 伪选择器避免 strict mode violation
- 页面加载用 `wait_until="domcontentloaded"` 而非 `"load"`（TradingKey 资源多，load 容易超时）
- 登录流程已改为**单表单**：邮箱 + 密码同时填写 → 点击 Log In，无需 Next 步骤
- 默认超时: short=3s, medium=10s, long=30s（配置在 configs/config.yaml）
- 当 AI Pipeline 生成的 locator 失败时，优先用 `page.locator('input:visible')` 和 `page.locator('button:visible')` 遍历 DOM 确认实际结构

 **教训**: TradingKey 的登录 UI 可能会随版本变化（多步表单 → 单表单），依
赖 AI Pipeline 生成元素定位时，**必须验证生成的 locator 在实际页面上是否
有效**，不要盲目相信 AI 返回的 placeholder 文本。