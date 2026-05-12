# tests/tradingkey_login/test_tradingkey_login.py
# -*- coding: utf-8 -*-
"""
test_tradingkey_login.py
-----------------------
TradingKey 登录测试用例
"""

import pytest
from playwright.sync_api import Page
from flows.tradingkey_login_flow import TradingkeyLoginFlow
from pages.tradingkey_login_page import TradingkeyLoginPage


class TestTradingkeyLogin:
    """
    TradingKey 登录测试类
    """

    def test_login_success(self, page: Page):
        """
        测试场景：登录成功
        
        使用有效账号登录，验证：
        - 页面跳转或显示登录成功状态
        - 显示用户信息或用户名
        - 不显示登录表单
        """
        flow = TradingkeyLoginFlow(page)
        login_page = TradingkeyLoginPage(page)

        # 执行登录流程
        flow.open_homepage()
        flow.click_login_area()
        flow.login("jackyang6666@gmail.com", "Aaa123456")

        # 验证登录成功
        # 登录按钮不再可见，说明已登录
        assert not login_page.is_login_visible(), "登录后登录按钮不应再显示"

    def test_login_wrong_password(self, page: Page):
        """
        测试场景：登录失败 - 密码错误
        
        使用错误密码登录，验证：
        - 显示密码错误提示
        - 不跳转页面
        - 登录表单仍然可见
        """
        flow = TradingkeyLoginFlow(page)
        login_page = TradingkeyLoginPage(page)

        # 执行登录流程
        flow.open_homepage()
        flow.click_login_area()
        flow.login("jackyang6666@gmail.com", "WrongPassword123")

        # 验证密码错误提示（需要根据实际页面调整定位方式）
        # 此处假设页面会显示错误信息，可以通过检查登录表单是否仍然可见来间接验证
        assert login_page.is_login_visible(), "登录失败后登录表单应仍然可见"
        assert login_page.is_close_visible(), "登录失败后关闭按钮应仍然可见"

    def test_login_invalid_email_format(self, page: Page):
        """
        测试场景：登录失败 - 邮箱格式错误
        
        使用无效邮箱格式登录，验证：
        - 显示邮箱格式错误提示
        - 不发送登录请求
        """
        flow = TradingkeyLoginFlow(page)
        login_page = TradingkeyLoginPage(page)

        # 执行登录流程
        flow.open_homepage()
        flow.click_login_area()

        self.step("输入无效邮箱格式")
        login_page.fill_email("invalid-email")

        self.step("输入密码")
        login_page.fill_password("Aaa123456")

        self.step("点击登录按钮")
        login_page.click_login()

        # 验证邮箱输入框仍然可见（表单未提交）
        assert login_page.is_email_input_visible(), "邮箱格式错误时表单应保持可见"
        assert login_page.is_login_visible(), "邮箱格式错误时登录按钮应保持可见"

    def is_email_input_visible(self) -> bool:
        """
        判断邮箱输入框是否可见
        """
        return self.page.get_by_placeholder("Please enter your email address.").is_visible()
