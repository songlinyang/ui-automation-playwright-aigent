# TradingKey 登录功能自动化测试生成指南

## 任务说明

**目标网站：** https://www.tradingkey.com/  
**测试功能：** 首页登录功能  
**测试账号：** jackyang6666@gmail.com  
**测试密码：** Aaa123456  

---

## 快速开始

### 步骤 1：配置 API Key

```bash
# 设置环境变量
export ANTHROPIC_API_KEY="your-api-key-here"
```

### 步骤 2：运行生成脚本

```bash
# 执行脚本
python3 generate_tradingkey_test.py
```

### 步骤 3：选择执行方式

脚本会提示你选择：
- **选项 1：分步执行**（推荐）- 每步可审阅和修改
- **选项 2：一键执行** - 快速生成所有代码

---

## 执行流程

### 分步执行流程

```
Step 1: 分析页面元素
  ↓ AI 访问 https://www.tradingkey.com/
  ↓ 识别登录区域的可交互元素
  ↓ 输出：邮箱输入框、密码输入框、登录按钮等
  ↓ [用户审阅]

Step 2: 生成元素定位 JSON
  ↓ 保存到 elements/tradingkey_login_page.json
  ↓ [用户可手动编辑调整定位策略]

Step 3: 生成 Page Object class
  ↓ 生成 pages/tradingkey_login_page.py
  ↓ 包含所有元素的定位器和操作方法
  ↓ [用户可手动编辑调整代码]

Step 4: 生成 Flow 和 Test
  ↓ 生成 flows/tradingkey_login_flow.py
  ↓ 生成 tests/tradingkey_login/test_tradingkey_login.py
  ↓ 包含 3 个测试用例：
     - 登录成功
     - 密码错误
     - 邮箱格式错误
```

---

## 生成的测试用例

### 用例 1：登录成功
```python
def test_login_success(page: Page):
    """
    测试场景：使用正确的账号密码登录
    账号：jackyang6666@gmail.com
    密码：Aaa123456
    """
    flow = TradingkeyLoginFlow(page)
    flow.login("jackyang6666@gmail.com", "Aaa123456")
    
    # 验证登录成功
    assert page.url != "https://www.tradingkey.com/"  # 页面跳转
    # 或其他登录成功的标识
```

### 用例 2：密码错误
```python
def test_login_wrong_password(page: Page):
    """
    测试场景：密码错误
    """
    flow = TradingkeyLoginFlow(page)
    flow.login("jackyang6666@gmail.com", "WrongPassword123")
    
    # 验证显示错误提示
    assert "密码错误" in page.content() or "password" in page.content().lower()
```

### 用例 3：邮箱格式错误
```python
def test_login_invalid_email(page: Page):
    """
    测试场景：邮箱格式错误
    """
    flow = TradingkeyLoginFlow(page)
    flow.login("invalid-email", "Aaa123456")
    
    # 验证显示格式错误提示
    assert "邮箱" in page.content() or "email" in page.content().lower()
```

---

## 生成的文件结构

```
ui-automation-playwright/
├── elements/
│   └── tradingkey_login_page.json          # 元素定位 JSON
├── pages/
│   └── tradingkey_login_page.py            # Page Object class
├── flows/
│   └── tradingkey_login_flow.py            # 登录业务流程
└── tests/
    └── tradingkey_login/
        ├── __init__.py
        └── test_tradingkey_login.py        # 测试用例
```

---

## 执行测试

### 安装 Playwright 浏览器

```bash
python3 -m playwright install chromium
```

### 运行测试

```bash
# 运行所有测试
python3 -m pytest tests/tradingkey_login/ -v

# 运行单个测试
python3 -m pytest tests/tradingkey_login/test_tradingkey_login.py::test_login_success -v

# 生成 HTML 报告
python3 -m pytest tests/tradingkey_login/ -v --html=reports/tradingkey-report.html --self-contained-html
```

---

## 预期输出示例

### Step 1 输出示例
```
✓ 页面分析完成！
识别到 3 个元素:
  - email_input: 邮箱输入框 (input)
  - password_input: 密码输入框 (input)
  - login_button: 登录按钮 (button)
```

### 元素 JSON 示例
```json
{
  "page": "tradingkey_login_page",
  "description": "TradingKey 登录页面",
  "url": "https://www.tradingkey.com/",
  "elements": [
    {
      "name": "email_input",
      "description": "邮箱输入框",
      "element_type": "input",
      "locator_type": "placeholder",
      "locator_value": "Email",
      "locator_code": "page.get_by_placeholder('Email')",
      "tags": ["form", "login"]
    },
    {
      "name": "password_input",
      "description": "密码输入框",
      "element_type": "input",
      "locator_type": "placeholder",
      "locator_value": "Password",
      "locator_code": "page.get_by_placeholder('Password')",
      "tags": ["form", "login"]
    },
    {
      "name": "login_button",
      "description": "登录按钮",
      "element_type": "button",
      "locator_type": "role",
      "locator_value": "button",
      "locator_code": "page.get_by_role('button', name='Login', exact=True)",
      "tags": ["form", "submit"]
    }
  ]
}
```

---

## 注意事项

### 1. 网站可能的情况

- **登录在弹窗中**：AI 会识别弹窗内的元素
- **需要先点击登录按钮**：可能需要手动调整 Flow 添加打开登录弹窗的步骤
- **有验证码**：需要手动处理验证码逻辑
- **动态加载**：AI 会等待页面稳定后再分析

### 2. 可能需要调整的地方

- **元素定位**：如果 AI 识别的定位不准确，编辑 `elements/tradingkey_login_page.json`
- **登录流程**：如果需要额外步骤（如点击"登录"按钮打开表单），编辑 `flows/tradingkey_login_flow.py`
- **断言逻辑**：根据实际登录成功的标识调整 `tests/tradingkey_login/test_tradingkey_login.py`

### 3. 安全提示

⚠️ **测试账号密码已硬编码在代码中，请注意：**
- 不要将包含真实密码的代码提交到公共仓库
- 建议使用环境变量或配置文件管理敏感信息
- 测试完成后及时修改密码

---

## 故障排查

### 问题 1：API Key 错误
```
✗ Pipeline 初始化失败: Claude API Key 未配置
```
**解决：** 确保正确设置了 `ANTHROPIC_API_KEY` 环境变量

### 问题 2：页面访问超时
```
✗ 页面分析失败: Timeout 30000ms exceeded
```
**解决：** 
- 检查网络连接
- 确认网站可访问
- 增加超时时间（修改 `page_analyzer.py` 中的 timeout 参数）

### 问题 3：元素定位不准确
```
✓ 识别到 0 个元素
```
**解决：**
- 手动访问网站确认登录表单是否存在
- 检查是否需要先点击某个按钮才显示登录表单
- 调整 `target` 描述更具体

### 问题 4：生成的代码无法运行
**解决：**
- 检查生成的代码语法
- 手动调整导入语句
- 参考现有的 `pages/login_page.py` 代码风格

---

## 手动调整示例

### 如果登录在弹窗中

编辑 `flows/tradingkey_login_flow.py`：

```python
def login(self, email: str, password: str):
    self.step("点击打开登录弹窗")
    self.page.get_by_text("Login").click()  # 添加这一步
    
    self.step("输入邮箱")
    self.login_page.fill_email(email)
    
    self.step("输入密码")
    self.login_page.fill_password(password)
    
    self.step("点击登录按钮")
    self.login_page.click_login()
    
    self.wait_page_stable(state="networkidle")
```

---

## 下一步

1. **运行脚本生成测试代码**
   ```bash
   python3 generate_tradingkey_test.py
   ```

2. **审阅生成的代码**
   - 检查元素定位是否准确
   - 确认登录流程是否完整

3. **执行测试**
   ```bash
   python3 -m pytest tests/tradingkey_login/ -v
   ```

4. **根据结果调整**
   - 如果测试失败，根据错误信息调整代码
   - 优化元素定位和断言逻辑

---

**准备好了吗？运行 `python3 generate_tradingkey_test.py` 开始生成！**
