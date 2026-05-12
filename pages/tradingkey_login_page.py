# pages/tradingkey_login_page.py
# -*- coding: utf-8 -*-
"""
tradingkey_login_page.py
------------------------
登录弹窗页面
"""

from playwright.sync_api import Locator, Page
from framework.core.base_page import BasePage
from framework.core.config_loader import get_config


class TradingkeyLoginPage(BasePage):
    """
    登录弹窗页面 Page Object
    """

    def __init__(self, page: Page):
        super().__init__(page)
        config = get_config()
        app_cfg = config.get("app", {})
        base_url = app_cfg.get("base_url", "").rstrip("/")
        self._url = "https://www.tradingkey.com"

    def open(self) -> None:
        """打开登录页面（需先点击页面上的 Log in 链接）"""
        self.page.goto(self._url, wait_until="domcontentloaded")

    # ===== 定位器方法 =====

    def _email_input(self) -> Locator:
        """内部方法：返回邮箱输入框的 Locator"""
        return self.page.get_by_placeholder("Please enter your email address.")

    def _password_input(self) -> Locator:
        """内部方法：返回密码输入框的 Locator"""
        return self.page.get_by_placeholder("Password", exact=True)

    def _login_button(self) -> Locator:
        """内部方法：返回登录按钮的 Locator"""
        return self.page.get_by_role("button", name="Log In", exact=True)

    # ===== 操作方法 =====

    # --- 邮箱输入框 ---
    def fill_email(self, value: str) -> None:
        """在邮箱输入框中输入文本"""
        self._email_input().fill(value)

    def clear_email(self) -> None:
        """清空邮箱输入框"""
        self._email_input().clear()

    def get_email_value(self) -> str:
        """获取邮箱输入框的值"""
        return self._email_input().input_value()

    # --- 密码输入框 ---
    def fill_password(self, value: str) -> None:
        """在密码输入框中输入文本"""
        self._password_input().fill(value)

    def clear_password(self) -> None:
        """清空密码输入框"""
        self._password_input().clear()

    def get_password_value(self) -> str:
        """获取密码输入框的值"""
        return self._password_input().input_value()

    # --- 登录按钮 ---
    def click_login(self) -> None:
        """点击登录按钮"""
        self._login_button().click()

    def is_login_visible(self) -> bool:
        """判断登录按钮是否可见"""
        return self._login_button().is_visible()

    def wait_for_login_button_ready(self, timeout: int = 10000) -> None:
        """等待登录按钮变为可点击状态"""
        button = self._login_button()
        button.wait_for(state="visible", timeout=timeout)
        self.page.wait_for_timeout(500)

    # ===== 弹窗等待方法 =====
    def wait_for_modal_open(self, timeout: int = 10000) -> None:
        """等待登录弹窗出现"""
        self._email_input().wait_for(state="visible", timeout=timeout)

    def wait_for_modal_closed(self, timeout: int = 10000) -> None:
        """等待登录弹窗关闭"""
        self._email_input().wait_for(state="hidden", timeout=timeout)

    def is_close_modal_visible(self) -> bool:
        """判断登录弹窗是否仍然可见"""
        return self._email_input().is_visible()
