"""预设分类常量与校验。"""

CATEGORIES = ("餐饮", "交通", "学习", "娱乐", "购物", "日用", "医疗", "其他")


def is_valid(category: str) -> bool:
    """判断某个分类是否在预设分类内。"""
    return category in CATEGORIES
