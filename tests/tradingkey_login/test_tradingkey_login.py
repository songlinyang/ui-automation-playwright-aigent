# tests/tradingkey_login/test_tradingkey_login.py
# -*- coding: utf-8 -*-
"""
test_tradingkey_login.py
------------------------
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
        测试场景：使用有效账号登录成功
        """
        flow = TradingkeyLoginFlow(page)
        login_page = TradingkeyLoginPage(page)

        # 执行登录操作（使用有效的测试账号）
        flow.login("jackyang6666@gmail.com", "Aaa123456")

        # 验证登录成功：登录弹窗应关闭（邮箱输入框不可见）
        assert not login_page.is_close_modal_visible(), "登录成功后登录弹窗应关闭"

    @pytest.mark.parametrize("email,password,expected_error", [
        ("jackyang6666@gmail.com", "WrongPassword123", "密码错误"),
        ("invalid-email", "Aaa123456", "邮箱格式错误"),
    ])
    def test_login_failure(self, page: Page, email: str, password: str, expected_error: str):
        """
        测试场景：登录失败（密码错误 / 邮箱格式错误）
        """
        flow = TradingkeyLoginFlow(page)
        login_page = TradingkeyLoginPage(page)

        # 执行登录操作（使用错误凭据）
        flow.login(email, password)

        # 验证登录失败：弹窗仍然可见
        assert login_page.is_close_modal_visible(), "登录失败后登录弹窗应仍然可见"

        # 验证错误提示文字存在
        error_locator = page.get_by_text(expected_error, exact=False)
        assert error_locator.is_visible(), f"应显示包含'{expected_error}'的错误提示"
