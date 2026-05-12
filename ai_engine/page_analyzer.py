# ai_engine/page_analyzer.py
# -*- coding: utf-8 -*-
"""
页面元素分析器

通过 Playwright 访问页面，获取 DOM，调用 AI 分析元素
"""

import json
import re
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, Browser, Page

from typing import Optional
from ai_engine.ai_client import AIClient
from framework.core.config_loader import get_config
from framework.core.logger import get_logger

logger = get_logger()


class PageAnalyzer:
    """通过 Playwright 访问页面，获取 DOM，调用 AI 分析元素"""

    def __init__(self, ai_client: Optional[AIClient] = None):
        """
        初始化页面分析器

        :param ai_client: AI 客户端实例，未传则自动创建
        """
        self.ai_client = ai_client or AIClient()
        self.config = get_config()

    def analyze(
        self,
        url: str,
        target: str,
        use_auth: bool = False,
        headless: bool = True,
    ) -> dict:
        """
        分析页面元素

        :param url: 目标页面 URL
        :param target: 目标区域描述（如"登录表单区域"）
        :param use_auth: 是否使用 storage_state 登录态
        :param headless: 是否无头模式
        :return: 元素分析结果（dict）
        """
        total_start = time.time()
        logger.info(f"[Page Analyzer] 开始分析页面: {url}")
        logger.info(f"[Page Analyzer] 目标区域: {target}")

        # 1. 获取页面 DOM
        logger.info("[Page Analyzer] >>> 阶段 1/2: 访问页面并获取 DOM...")
        stage_start = time.time()
        dom_content = self._get_page_dom(url, target, use_auth, headless)
        logger.info(
            f"[Page Analyzer] <<< 阶段 1/2 完成，耗时 {time.time() - stage_start:.1f}s，"
            f"DOM 大小: {len(dom_content)} 字符"
        )

        # 2. 调用 AI 分析
        logger.info("[Page Analyzer] >>> 阶段 2/2: 调用 AI 分析元素（此步骤可能需要 10-30 秒）...")
        stage_start = time.time()
        result_json = self.ai_client.analyze_page(dom_content, target)
        logger.info(
            f"[Page Analyzer] <<< 阶段 2/2 完成，AI 分析耗时 {time.time() - stage_start:.1f}s"
        )

        # 3. 解析 JSON
        try:
            # Strip markdown code fences if present
            cleaned = result_json.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(r"^```(?:json)?\s*\n?", "", cleaned)
                cleaned = re.sub(r"\n?```\s*$", "", cleaned)
                cleaned = cleaned.strip()
            result = json.loads(cleaned)
            element_count = len(result.get('elements', []))
            total_time = time.time() - total_start
            logger.info(
                f"[Page Analyzer] 分析完成！识别到 {element_count} 个元素，"
                f"总耗时 {total_time:.1f}s"
            )
            return result
        except json.JSONDecodeError as e:
            logger.error(f"[Page Analyzer] AI 返回的 JSON 格式错误: {e}")
            logger.error(f"原始返回内容: {result_json}")
            raise ValueError(f"AI 返回的 JSON 格式错误: {e}")

    def _get_page_dom(
        self,
        url: str,
        target: str = "",
        use_auth: bool = False,
        headless: bool = True,
    ) -> str:
        """
        通过 Playwright 获取页面 DOM

        :param url: 目标页面 URL
        :param target: 分析目标区域（如"登录"、"导航栏"等）
        :param use_auth: 是否使用 storage_state 登录态
        :param headless: 是否无头模式
        :return: 页面 DOM 内容
        """
        logger.info(f"[Page Analyzer]   1a. 启动浏览器 ({'无头' if headless else '有头'}模式)...")

        browser_cfg = self.config.get("browser", {})
        browser_type = browser_cfg.get("type", "chromium")
        t = time.time()

        with sync_playwright() as p:
            # 启动浏览器
            if browser_type == "chromium":
                browser: Browser = p.chromium.launch(headless=headless)
            elif browser_type == "firefox":
                browser: Browser = p.firefox.launch(headless=headless)
            elif browser_type == "webkit":
                browser: Browser = p.webkit.launch(headless=headless)
            else:
                raise ValueError(f"不支持的浏览器类型: {browser_type}")

            logger.info(f"[Page Analyzer]   1a. 浏览器启动完成，耗时 {time.time() - t:.1f}s")

            # 创建上下文（可选加载登录态）
            context_options = {}
            if use_auth:
                storage_state_path = Path("artifacts/storage_state.json")
                if storage_state_path.exists():
                    context_options["storage_state"] = str(storage_state_path)
                    logger.info("[Page Analyzer]   使用 storage_state 登录态")
                else:
                    logger.warning(
                        "[Page Analyzer]   storage_state.json 不存在，跳过登录态加载"
                    )

            # 使用真实 User-Agent 避免被反爬机制拦截 (403)
            context_options.setdefault(
                "user_agent",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0.0.0 Safari/537.36",
            )
            context_options.setdefault("viewport", {"width": 1920, "height": 1080})
            context_options.setdefault("locale", "en-US")

            if use_auth:
                storage_state_path = Path("artifacts/storage_state.json")
                if storage_state_path.exists():
                    context_options["storage_state"] = str(storage_state_path)
                    logger.info("[Page Analyzer]   使用 storage_state 登录态")
                else:
                    logger.warning(
                        "[Page Analyzer]   storage_state.json 不存在，跳过登录态加载"
                    )

            context = browser.new_context(**context_options)
            page: Page = context.new_page()

            try:
                # 访问页面
                logger.info(f"[Page Analyzer]   1b. 访问页面: {url}")
                t = time.time()
                resp = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                status = resp.status if resp else 0
                logger.info(
                    f"[Page Analyzer]   1b. 页面响应状态码: {status}，耗时 {time.time() - t:.1f}s"
                )

                if status == 403:
                    # 某些网站 headless 首次会被拦截，等待后重试一次
                    logger.warning("[Page Analyzer]   收到 403，等待 3 秒后重试...")
                    page.wait_for_timeout(3000)
                    resp = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    status = resp.status if resp else 0
                    logger.info(f"[Page Analyzer]   重试后状态码: {status}")

                if status >= 400:
                    raise RuntimeError(
                        f"页面访问失败，HTTP {status}: {url}"
                    )

                # 等待页面渲染稳定：先尝试 networkidle，若超时则继续（SPA 页面可能永不 idle）
                logger.info("[Page Analyzer]   1c. 等待页面渲染稳定...")
                t = time.time()
                try:
                    page.wait_for_load_state("networkidle", timeout=10000)
                    logger.info(
                        f"[Page Analyzer]   1c. networkidle 达成，耗时 {time.time() - t:.1f}s"
                    )
                except Exception:
                    logger.info(
                        f"[Page Analyzer]   1c. networkidle 超时（{time.time() - t:.1f}s），"
                        "页面可能有持续网络活动，继续获取 DOM..."
                    )

                # SPA 页面 JS 渲染可能需要更长时间，额外等待
                page.wait_for_timeout(2000)

                # 获取初始 DOM
                logger.info("[Page Analyzer]   1d. 提取页面 DOM...")
                t = time.time()
                dom_content = page.content()
                logger.info(
                    f"[Page Analyzer]   1d. DOM 提取完成，长度: {len(dom_content)} 字符，"
                    f"耗时 {time.time() - t:.1f}s"
                )

                # ===== TradingKey 特殊处理：触发登录弹窗获取完整 DOM =====
                # 很多现代网站（TradingKey 等）的关键 UI 元素（登录弹窗、菜单等）
                # 是动态渲染的，点击触发器后才出现在 DOM 中。
                # 如果目标区域包含"登录"，自动点击触发器并等待弹窗出现后再提取一次 DOM，
                # 这样 AI 就能看到完整的登录表单结构。
                if target and any(kw in target.lower() for kw in ["登录", "login", "sign"]):
                    logger.info("[Page Analyzer]   1e. 检测到登录相关目标，尝试触发登录弹窗...")
                    try:
                        # 尝试点击 "Log in" 触发器
                        login_trigger = page.get_by_role("banner").get_by_text("Log in")
                        login_trigger.wait_for(state="visible", timeout=8000)
                        login_trigger.click()
                        logger.info("[Page Analyzer]   1e. 已点击登录触发器，等待弹窗渲染...")

                        # 等待弹窗中的关键元素出现（比固定时间更可靠）
                        try:
                            page.get_by_placeholder("Please enter your email address.").wait_for(
                                state="visible", timeout=8000
                            )
                            logger.info("[Page Analyzer]   1e. 登录弹窗邮箱输入框已可见")
                        except Exception:
                            # 回退：等待 DOM 变化
                            page.wait_for_timeout(3000)
                            logger.info("[Page Analyzer]   1e. 等待超时，继续提取 DOM")

                        # 重新获取 DOM，此时弹窗已渲染
                        dom_content_with_modal = page.content()
                        logger.info(
                            f"[Page Analyzer]   1e. 弹窗 DOM 提取完成，"
                            f"长度: {len(dom_content_with_modal)} 字符"
                        )
                        # 如果弹窗确实增加了内容（弹窗确实出现了），使用扩展后的 DOM
                        if len(dom_content_with_modal) > len(dom_content) * 1.02:
                            dom_content = dom_content_with_modal
                            logger.info("[Page Analyzer]   1e. 弹窗 DOM 已合并到分析内容中")
                        else:
                            logger.info("[Page Analyzer]   1e. 弹窗 DOM 内容无显著变化，跳过")
                    except Exception as e:
                        logger.warning(f"[Page Analyzer]   1e. 触发登录弹窗失败: {e}，使用原始 DOM")

                # 获取 DOM（弹窗逻辑已更新 dom_content）
                logger.info(
                    f"[Page Analyzer]   最终 DOM 长度: {len(dom_content)} 字符"
                )

                return dom_content

            finally:
                context.close()
                browser.close()

    def analyze_with_screenshot(
        self,
        url: str,
        target: str,
        use_auth: bool = False,
        screenshot_path: Optional[str] = None,
    ) -> dict:
        """
        分析页面元素（带截图）

        :param url: 目标页面 URL
        :param target: 目标区域描述
        :param use_auth: 是否使用 storage_state 登录态
        :param screenshot_path: 截图保存路径，未传则自动生成
        :return: 元素分析结果（dict）
        """
        total_start = time.time()
        logger.info(f"[Page Analyzer] 开始分析页面（带截图）: {url}")
        logger.info(f"[Page Analyzer] 目标区域: {target}")

        browser_cfg = self.config.get("browser", {})
        browser_type = browser_cfg.get("type", "chromium")

        with sync_playwright() as p:
            # 启动浏览器
            if browser_type == "chromium":
                browser: Browser = p.chromium.launch(headless=True)
            elif browser_type == "firefox":
                browser: Browser = p.firefox.launch(headless=True)
            elif browser_type == "webkit":
                browser: Browser = p.webkit.launch(headless=True)
            else:
                raise ValueError(f"不支持的浏览器类型: {browser_type}")

            # 使用真实 User-Agent 避免被反爬机制拦截 (403)
            context_options = {}
            context_options.setdefault(
                "user_agent",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0.0.0 Safari/537.36",
            )
            context_options.setdefault("viewport", {"width": 1920, "height": 1080})
            context_options.setdefault("locale", "en-US")

            if use_auth:
                storage_state_path = Path("artifacts/storage_state.json")
                if storage_state_path.exists():
                    context_options["storage_state"] = str(storage_state_path)

            context = browser.new_context(**context_options)
            page: Page = context.new_page()

            try:
                # 访问页面
                logger.info(f"[Page Analyzer] 访问页面: {url}")
                t = time.time()
                resp = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                status = resp.status if resp else 0
                logger.info(
                    f"[Page Analyzer] 页面响应状态码: {status}，耗时 {time.time() - t:.1f}s"
                )

                if status == 403:
                    logger.warning("[Page Analyzer] 收到 403，等待 3 秒后重试...")
                    page.wait_for_timeout(3000)
                    resp = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    status = resp.status if resp else 0
                    logger.info(f"[Page Analyzer] 重试后状态码: {status}")

                if status >= 400:
                    raise RuntimeError(f"页面访问失败，HTTP {status}: {url}")

                logger.info("[Page Analyzer] 等待页面渲染稳定...")
                t = time.time()
                try:
                    page.wait_for_load_state("networkidle", timeout=8000)
                    logger.info(
                        f"[Page Analyzer] networkidle 达成，耗时 {time.time() - t:.1f}s"
                    )
                except Exception:
                    logger.info(
                        f"[Page Analyzer] networkidle 超时（{time.time() - t:.1f}s），继续..."
                    )

                # 截图
                if not screenshot_path:
                    screenshot_path = "reports/screenshots/page_analysis.png"
                Path(screenshot_path).parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=screenshot_path, full_page=True)
                logger.info(f"[Page Analyzer] 截图已保存: {screenshot_path}")

                # 获取 DOM
                dom_content = page.content()
                logger.info(f"[Page Analyzer] DOM 提取完成，长度: {len(dom_content)} 字符")

                # 调用 AI 分析
                logger.info("[Page Analyzer] >>> 调用 AI 分析元素（可能需要 10-30 秒）...")
                stage_start = time.time()
                result_json = self.ai_client.analyze_page(dom_content, target)
                logger.info(
                    f"[Page Analyzer] <<< AI 分析完成，耗时 {time.time() - stage_start:.1f}s"
                )

                cleaned = result_json.strip()
                if cleaned.startswith("```"):
                    cleaned = re.sub(r"^```(?:json)?\s*\n?", "", cleaned)
                    cleaned = re.sub(r"\n?```\s*$", "", cleaned)
                    cleaned = cleaned.strip()
                result = json.loads(cleaned)
                element_count = len(result.get('elements', []))
                total_time = time.time() - total_start
                logger.info(
                    f"[Page Analyzer] 分析完成！识别到 {element_count} 个元素，"
                    f"总耗时 {total_time:.1f}s"
                )
                return result

            finally:
                context.close()
                browser.close()
