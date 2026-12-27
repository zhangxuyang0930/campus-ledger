"""金额的「元 ↔ 分」解析与格式化。

内部统一用「分」（整数）存储，展示时转回元，全程整数运算、无浮点误差。
"""

import re

_AMOUNT_RE = re.compile(r"^\d+(?:\.\d{1,2})?$")


def parse_amount(s: str) -> int:
    """把金额字符串（元）解析为「分」整数。

    接受 "25"、"12.5"、"12.50"；拒绝空、非数字、<= 0、超过两位小数、负号、
    科学计数法（如 "1e2"）。
    """
    if not isinstance(s, str):
        raise ValueError("金额必须是字符串")
    text = s.strip()
    if not _AMOUNT_RE.fullmatch(text):
        raise ValueError(f"金额格式不正确：{s!r}")
    if "." in text:
        yuan, frac = text.split(".", 1)
        cents = int(yuan) * 100 + int(frac.ljust(2, "0"))
    else:
        cents = int(text) * 100
    if cents <= 0:
        raise ValueError("金额必须大于 0")
    return cents


def format_amount(cents: int) -> str:
    """把「分」整数格式化为两位小数的元字符串，如 1250 -> "12.50"。"""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"
