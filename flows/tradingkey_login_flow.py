# flows/tradingkey_login_flow.py
# -*- coding: utf-8 -*-
"""
tradingkey_login_flow.py
-----------------------
TradingKey 网站登录业务流程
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

    def open_homepage(self) -> None:
        """
        打开 TradingKey 首页
        """
        self.step("打开 TradingKey 首页")
        self.login_page.open()
        self.wait_page_stable(state="networkidle")

    def login(self, email: str, password: str) -> None:
        """
        执行标准登录操作（邮箱 + 密码方式）
        
        :param email: 邮箱地址
        :param password: 密码
        """
        self.step("输入邮箱地址")
        self.login_page.fill_email(email)

        self.step("输入密码")
        self.login_page.fill_password(password)

        self.step("点击登录按钮")
        self.login_page.click_login()

        self.wait_page_stable(state="networkidle")

    def login_with_credentials(self, email: str, password: str) -> None:
        """
        完整的登录流程：打开首页 + 执行登录
        
        :param email: 邮箱地址
        :param password: 密码
        """
        self.open_homepage()
        self.login(email, password)

    def click_login_area(self) -> None:
        """
        点击登录区域（如果登录入口在 Header）
        """
        self.step("找到并点击登录区域")
        self.page.get_by_role("banner").get_by_text("Log in").click()
        self.wait_page_stable(state="domcontentloaded")
