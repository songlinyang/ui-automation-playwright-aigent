# ai_engine/knowledge_loader.py
# -*- coding: utf-8 -*-
"""
CLAUDE.md Knowledge Loader

从 CLAUDE.md 动态提取元素定位知识，注入 AI Pipeline prompt。
"""

from pathlib import Path
from typing import Optional

from framework.core.logger import get_logger

logger = get_logger()

_KNOWLEDGE_START_MARKER = "## TradingKey 页面元素定位"
_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_knowledge(claude_md_path: Optional[Path] = None) -> Optional[str]:
    """
    从 CLAUDE.md 提取元素定位知识。

    提取 "## TradingKey 页面元素定位" 到文件末尾的所有内容，
    包含：定位表、诊断记录、Key Conventions。

    :param claude_md_path: CLAUDE.md 路径，默认项目根目录
    :return: 知识文本，不可用时返回 None
    """
    path = claude_md_path or (_PROJECT_ROOT / "CLAUDE.md")

    if not path.exists():
        logger.warning(f"[Knowledge Loader] CLAUDE.md not found: {path}")
        return None

    try:
        content = path.read_text(encoding="utf-8")
    except Exception as e:
        logger.warning(f"[Knowledge Loader] Failed to read CLAUDE.md: {e}")
        return None

    start_idx = content.find(_KNOWLEDGE_START_MARKER)
    if start_idx == -1:
        logger.warning(
            "[Knowledge Loader] Marker '## TradingKey 页面元素定位' "
            "not found in CLAUDE.md"
        )
        return None

    knowledge = content[start_idx:].strip()
    logger.info(
        f"[Knowledge Loader] Extracted {len(knowledge)} chars from CLAUDE.md"
    )
    return knowledge
