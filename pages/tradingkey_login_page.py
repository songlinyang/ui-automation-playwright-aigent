# pages/tradingkey_login_page.py
# -*- coding: utf-8 -*-
"""
tradingkey_login_page.py
-----------------------
TradingKey 网站登录弹窗（Modal 弹层）Page Object
"""

from playwright.sync_api import Locator, Page
from framework.core.base_page import BasePage
from framework.core.config_loader import get_config


class TradingkeyLoginPage(BasePage):
    """
    TradingKey 登录弹窗 Page Object
    """

    def __init__(self, page: Page):
        super().__init__(page)
        config = get_config()
        app_cfg = config.get("app", {})
        base_url = app_cfg.get("base_url", "").rstrip("/")
        self._url = "https://www.tradingkey.com"

    def open(self) -> None:
        """打开 TradingKey 首页（登录弹窗由 Header 触发）"""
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
        return self.page.locator('button:has-text("Log In"):visible')

    def _close_button(self) -> Locator:
        """内部方法：返回关闭弹窗按钮的 Locator"""
        return self.page.locator(".close-ef5d64af:visible").first

    def _password_toggle(self) -> Locator:
        """内部方法：返回密码显示/隐藏切换按钮的 Locator"""
        return self.page.locator(".eye-fad121bb:visible").first

    def _third_party_google(self) -> Locator:
        """内部方法：返回 Google 第三方登录按钮的 Locator"""
        return self.page.locator('li:has-text("Continue with Google"):visible')

    def _third_party_apple(self) -> Locator:
        """内部方法：返回 Apple 第三方登录按钮的 Locator"""
        return self.page.locator('li:has-text("Continue with Apple"):visible')

    def _third_party_facebook(self) -> Locator:
        """内部方法：返回 Facebook 第三方登录按钮的 Locator"""
        return self.page.locator('li:has-text("Continue with Facebook"):visible')

    def _forgot_password_link(self) -> Locator:
        """内部方法：返回忘记密码链接的 Locator"""
        return self.page.get_by_text("Forgot Password?", exact=True)

    def _free_signup_link(self) -> Locator:
        """内部方法：返回免费注册链接的 Locator"""
        return self.page.get_by_text("Free signup", exact=True)

    # ===== 操作方法 =====

    def fill_email(self, value: str) -> None:
        """在邮箱输入框中输入文本"""
        self._email_input().fill(value)

    def clear_email(self) -> None:
        """清空邮箱输入框"""
        self._email_input().clear()

    def get_email_value(self) -> str:
        """获取邮箱输入框的值"""
        return self._email_input().input_value()

    def fill_password(self, value: str) -> None:
        """在密码输入框中输入文本"""
        self._password_input().fill(value)

    def clear_password(self) -> None:
        """清空密码输入框"""
        self._password_input().clear()

    def get_password_value(self) -> str:
        """获取密码输入框的值"""
        return self._password_input().input_value()

    def click_login(self) -> None:
        """点击登录按钮"""
        self._login_button().click()

    def is_login_visible(self) -> bool:
        """判断登录按钮是否可见"""
        return self._login_button().is_visible()

    def click_close(self) -> None:
        """点击关闭弹窗按钮"""
        self._close_button().click()

    def is_close_visible(self) -> bool:
        """判断关闭按钮是否可见"""
        return self._close_button().is_visible()

    def click_password_toggle(self) -> None:
        """点击密码显示/隐藏切换按钮"""
        self._password_toggle().click()

    def is_password_toggle_visible(self) -> bool:
        """判断密码切换按钮是否可见"""
        return self._password_toggle().is_visible()

    def click_google(self) -> None:
        """点击 Google 第三方登录按钮"""
        self._third_party_google().click()

    def is_google_visible(self) -> bool:
        """判断 Google 登录按钮是否可见"""
        return self._third_party_google().is_visible()

    def click_apple(self) -> None:
        """点击 Apple 第三方登录按钮"""
        self._third_party_apple().click()

    def is_apple_visible(self) -> bool:
        """判断 Apple 登录按钮是否可见"""
        return self._third_party_apple().is_visible()

    def click_facebook(self) -> None:
        """点击 Facebook 第三方登录按钮"""
        self._third_party_facebook().click()

    def is_facebook_visible(self) -> bool:
        """判断 Facebook 登录按钮是否可见"""
        return self._third_party_facebook().is_visible()

    def click_forgot_password(self) -> None:
        """点击忘记密码链接"""
        self._forgot_password_link().click()

    def get_forgot_password_href(self) -> str:
        """获取忘记密码链接的目标 URL"""
        return self._forgot_password_link().get_attribute("href") or ""

    def click_free_signup(self) -> None:
        """点击免费注册链接"""
        self._free_signup_link().click()

    def get_free_signup_href(self) -> str:
        """获取免费注册链接的目标 URL"""
        return self._free_signup_link().get_attribute("href") or ""
