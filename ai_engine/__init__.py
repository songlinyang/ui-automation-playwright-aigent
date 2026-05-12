# ai_engine/__init__.py
# -*- coding: utf-8 -*-
"""
AI 驱动 UI 自动化测试引擎

提供页面元素分析、Page Object 生成、Flow 生成等能力
"""

from ai_engine.ai_client import AIClient
from ai_engine.page_analyzer import PageAnalyzer
from ai_engine.element_generator import ElementGenerator
from ai_engine.page_class_generator import PageClassGenerator
from ai_engine.flow_generator import FlowGenerator

__all__ = [
    "AIClient",
    "PageAnalyzer",
    "ElementGenerator",
    "PageClassGenerator",
    "FlowGenerator",
]
