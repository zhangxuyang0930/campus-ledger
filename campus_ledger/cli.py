"""命令行入口：argparse 子命令 + 各命令处理函数。"""

from __future__ import annotations

import argparse
from datetime import date

from . import categories as categories_mod
from . import db
from .money import format_amount, parse_amount


# ---------------------------------------------------------------------------
# 参数解析
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="campus-ledger",
        description="大学生的命令行记账工具",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="记一笔")
    p_add.add_argument("amount", help="金额（元），如 12.5")
    p_add.add_argument("category", help="分类")
    p_add.add_argument("desc", nargs="*", help="说明（可含空格）")
    p_add.add_argument("--date", help="日期 YYYY-MM-DD，默认今天")
    p_add.set_defaults(func=cmd_add)

    return parser


# ---------------------------------------------------------------------------
# 校验辅助
# ---------------------------------------------------------------------------

def _parse_amount(text: str) -> int:
    try:
        return parse_amount(text)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None


def _validate_category(category: str) -> str:
    if not categories_mod.is_valid(category):
        choices = "、".join(categories_mod.CATEGORIES)
        raise SystemExit(f"无效分类：{category!r}，可选：{choices}")
    return category


def _parse_date(text: str | None) -> str:
    if text is None:
        return date.today().isoformat()
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        raise SystemExit(f"日期格式不正确：{text!r}，应为 YYYY-MM-DD") from None


def _open_db():
    """打开账本连接。返回 (conn, path)，调用方负责关闭。"""
    path = db.resolve_db_path()
    return db.get_conn(path), path


# ---------------------------------------------------------------------------
# 命令处理
# ---------------------------------------------------------------------------

def cmd_add(args) -> None:
    cents = _parse_amount(args.amount)
    category = _validate_category(args.category)
    desc = " ".join(args.desc).strip()
    day = _parse_date(args.date)

    conn, _ = _open_db()
    try:
        entry_id = db.add_entry(conn, cents, category, desc, day)
    finally:
        conn.close()

    print(f"已记录 #{entry_id}  {day}  {format_amount(cents)} 元  [{category}]  {desc}")


# ---------------------------------------------------------------------------
# 输出辅助
# ---------------------------------------------------------------------------

def main(argv=None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
