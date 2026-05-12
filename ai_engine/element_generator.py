# ai_engine/element_generator.py
# -*- coding: utf-8 -*-
"""
元素定位 JSON 生成器

将 AI 分析结果转换为标准 JSON 并存储
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, List

from framework.core.logger import get_logger

logger = get_logger()

# 检测 React/CSS Modules 哈希 class 的正则：如 logIn-e9832026、button_a3f2b1c
HASHED_CLASS_PATTERN = re.compile(r'[\w]+[-_][a-f0-9]{6,}')


class ElementGenerator:
    """将 AI 分析结果转换为标准 JSON 并存储"""

    def __init__(self, elements_dir: str = "elements"):
        """
        初始化元素生成器

        :param elements_dir: 元素 JSON 存储目录
        """
        self.elements_dir = Path(elements_dir)
        self.elements_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, analysis_result: dict, page_name: str) -> Path:
        """
        生成并存储元素定位 JSON

        :param analysis_result: AI 分析结果
        :param page_name: 页面名称（snake_case）
        :return: JSON 文件路径
        """
        logger.info(f"[Element Generator] 生成元素 JSON: {page_name}")

        # 校验格式
        if not self.validate(analysis_result):
            raise ValueError("AI 分析结果格式不符合要求")

        # 确保 page 字段与 page_name 一致
        analysis_result["page"] = page_name

        # 生成文件路径
        json_path = self.elements_dir / f"{page_name}.json"

        # 保存 JSON
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(analysis_result, f, ensure_ascii=False, indent=2)

        logger.info(f"[Element Generator] 元素 JSON 已保存: {json_path}")
        return json_path

    def load(self, page_name: str) -> dict:
        """
        加载已有的元素定位 JSON

        :param page_name: 页面名称
        :return: 元素定位数据
        """
        json_path = self.elements_dir / f"{page_name}.json"

        if not json_path.exists():
            raise FileNotFoundError(f"元素 JSON 文件不存在: {json_path}")

        logger.info(f"[Element Generator] 加载元素 JSON: {json_path}")

        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return data

    def validate(self, json_data: dict) -> bool:
        """
        校验 JSON 格式

        :param json_data: 待校验的 JSON 数据
        :return: 是否符合格式要求
        """
        # 必需字段
        required_fields = ["page", "elements"]
        for field in required_fields:
            if field not in json_data:
                logger.error(f"[Element Generator] 缺少必需字段: {field}")
                return False

        # 校验 elements 数组
        elements = json_data.get("elements", [])
        if not isinstance(elements, list):
            logger.error("[Element Generator] elements 字段必须是数组")
            return False

        # 校验每个元素
        element_required_fields = [
            "name",
            "description",
            "element_type",
            "locator_type",
            "locator_value",
            "locator_code",
        ]

        for idx, element in enumerate(elements):
            for field in element_required_fields:
                if field not in element:
                    logger.error(
                        f"[Element Generator] 元素 {idx} 缺少必需字段: {field}"
                    )
                    return False

            # 校验 element_type
            valid_types = [
                "input",
                "button",
                "select",
                "checkbox",
                "radio",
                "link",
                "text",
                "table",
            ]
            if element["element_type"] not in valid_types:
                logger.error(
                    f"[Element Generator] 元素 {idx} 的 element_type 无效: "
                    f"{element['element_type']}"
                )
                return False

            # 校验 locator_type
            valid_locator_types = [
                "placeholder",
                "role",
                "text",
                "test_id",
                "css",
                "xpath",
            ]
            if element["locator_type"] not in valid_locator_types:
                logger.error(
                    f"[Element Generator] 元素 {idx} 的 locator_type 无效: "
                    f"{element['locator_type']}"
                )
                return False

            # 检测 locator 中是否包含 React/CSS Modules 哈希 class
            locator_value = element.get("locator_value", "")
            locator_code = element.get("locator_code", "")
            for field_name, field_val in [("locator_value", locator_value), ("locator_code", locator_code)]:
                match = HASHED_CLASS_PATTERN.search(field_val)
                if match:
                    logger.warning(
                        f"[Element Generator] 元素 {idx} ({element['name']}) 的 {field_name} "
                        f"包含疑似哈希 class: '{match.group()}'。"
                        f"React/CSS Modules 的哈希 class 会在每次构建后变化，"
                        f"建议改用 text/role/placeholder 等语义化定位方式"
                    )

        logger.info("[Element Generator] JSON 格式校验通过")
        return True

    def list_pages(self) -> List[str]:
        """
        列出所有已存储的页面

        :return: 页面名称列表
        """
        json_files = list(self.elements_dir.glob("*.json"))
        page_names = [f.stem for f in json_files]
        logger.info(f"[Element Generator] 已存储的页面: {page_names}")
        return page_names

    def update_element(
        self,
        page_name: str,
        element_name: str,
        updates: Dict[str, Any],
    ) -> None:
        """
        更新指定元素的字段

        :param page_name: 页面名称
        :param element_name: 元素名称
        :param updates: 要更新的字段（字典）
        """
        logger.info(
            f"[Element Generator] 更新元素: {page_name}.{element_name}"
        )

        # 加载 JSON
        data = self.load(page_name)

        # 查找元素
        element_found = False
        for element in data["elements"]:
            if element["name"] == element_name:
                element.update(updates)
                element_found = True
                break

        if not element_found:
            raise ValueError(f"元素不存在: {element_name}")

        # 保存
        self.generate(data, page_name)
        logger.info(f"[Element Generator] 元素更新完成: {element_name}")

    def add_element(self, page_name: str, element: dict) -> None:
        """
        向页面添加新元素

        :param page_name: 页面名称
        :param element: 元素数据
        """
        logger.info(f"[Element Generator] 添加元素: {page_name}.{element['name']}")

        # 加载 JSON
        data = self.load(page_name)

        # 检查元素是否已存在
        for existing_element in data["elements"]:
            if existing_element["name"] == element["name"]:
                raise ValueError(f"元素已存在: {element['name']}")

        # 添加元素
        data["elements"].append(element)

        # 保存
        self.generate(data, page_name)
        logger.info(f"[Element Generator] 元素添加完成: {element['name']}")

    def remove_element(self, page_name: str, element_name: str) -> None:
        """
        从页面移除元素

        :param page_name: 页面名称
        :param element_name: 元素名称
        """
        logger.info(f"[Element Generator] 移除元素: {page_name}.{element_name}")

        # 加载 JSON
        data = self.load(page_name)

        # 移除元素
        original_count = len(data["elements"])
        data["elements"] = [
            e for e in data["elements"] if e["name"] != element_name
        ]

        if len(data["elements"]) == original_count:
            raise ValueError(f"元素不存在: {element_name}")

        # 保存
        self.generate(data, page_name)
        logger.info(f"[Element Generator] 元素移除完成: {element_name}")
