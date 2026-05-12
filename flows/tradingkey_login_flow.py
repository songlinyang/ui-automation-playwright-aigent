# flows/tradingkey_login_flow.py
# -*- coding: utf-8 -*-
"""
tradingkey_login_flow.py
------------------------
TradingKey 登录业务流程
"""

from playwright.sync_api import Page
from framework.core.base_flow import BaseFlow
from pages.tradingkey_login_page import TradingkeyLoginPage


class TradingkeyLoginFlow(BaseFlow):
    """
    TradingKey 登录业务流程类
    """

    def __init__(self, page: Page):
        super().__init__(page)
        self.login_page = TradingkeyLoginPage(page)

    def login(self, email: str, password: str) -> None:
        """
        执行 TradingKey 登录操作：打开首页 → 点击 Log in 打开弹窗 → 填写邮箱密码 → 点击登录

        :param email: 邮箱地址
        :param password: 密码
        """
        self.step("打开 TradingKey 首页")
        self.login_page.open()
        self.wait_page_stable(state="networkidle")

        self.step("点击 Header 中的 Log in 链接，打开登录弹窗")
        self.page.get_by_role("banner").get_by_text("Log in").click()
        self.login_page.wait_for_modal_open()

        self.step(f"输入邮箱: {email}")
        self.login_page.fill_email(email)
        self.page.wait_for_timeout(200)  # 等待输入事件处理

        self.step("输入密码")
        self.login_page.fill_password(password)
        self.page.wait_for_timeout(200)  # 等待输入事件处理

        self.step("等待登录按钮就绪")
        self.login_page.wait_for_login_button_ready()

        self.step("点击登录按钮")
        self.login_page.click_login()

        self.step("等待页面加载稳定")
        self.wait_page_stable(state="networkidle")
