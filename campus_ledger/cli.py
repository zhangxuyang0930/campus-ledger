"""命令行入口：argparse 子命令 + 各命令处理函数。"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import unicodedata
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

    p_list = sub.add_parser("list", help="列出最近的记录")
    p_list.add_argument("--limit", type=int, default=10, help="显示条数，默认 10")
    p_list.set_defaults(func=cmd_list)

    p_stats = sub.add_parser("stats", help="按月按分类统计")
    p_stats.add_argument("--month", help="月份 YYYY-MM，默认当月")
    p_stats.set_defaults(func=cmd_stats)

    p_export = sub.add_parser("export", help="导出 CSV")
    p_export.add_argument("--month", help="只导出某月 YYYY-MM，省略导出全部")
    p_export.add_argument("--output", help="写入文件路径，省略打印到 stdout")
    p_export.set_defaults(func=cmd_export)

    p_delete = sub.add_parser("delete", help="删除某条记录")
    p_delete.add_argument("id", type=int, help="记录 id")
    p_delete.add_argument("-y", "--yes", action="store_true", help="跳过确认，直接删除")
    p_delete.set_defaults(func=cmd_delete)

    p_edit = sub.add_parser("edit", help="编辑某条记录")
    p_edit.add_argument("id", type=int, help="记录 id")
    p_edit.add_argument("--amount", help="新金额（元）")
    p_edit.add_argument("--category", help="新分类")
    p_edit.add_argument("--desc", help="新说明")
    p_edit.add_argument("--date", help="新日期 YYYY-MM-DD")
    p_edit.set_defaults(func=cmd_edit)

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


_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def _parse_date(text: str | None) -> str:
    if text is None:
        return date.today().isoformat()
    m = _DATE_RE.match(text)
    if m is None:
        raise SystemExit(f"日期格式不正确：{text!r}，应为 YYYY-MM-DD")
    year, month, day = map(int, m.groups())
    try:
        date(year, month, day)
    except ValueError:
        raise SystemExit(f"日期格式不正确：{text!r}，应为 YYYY-MM-DD") from None
    return text


def _validate_month(text: str) -> str:
    if (
        len(text) != 7
        or text[4] != "-"
        or not text[:4].isdigit()
        or not text[5:].isdigit()
    ):
        raise SystemExit(f"月份格式不正确：{text!r}，应为 YYYY-MM")
    year = int(text[:4])
    month = int(text[5:])
    if year < 1 or not 1 <= month <= 12:
        raise SystemExit(f"月份格式不正确：{text!r}，应为 YYYY-MM")
    return text


def _parse_month(text: str | None) -> str:
    if text is None:
        return date.today().strftime("%Y-%m")
    return _validate_month(text)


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


def cmd_list(args) -> None:
    if args.limit < 1:
        raise SystemExit("--limit 必须 >= 1")

    conn, _ = _open_db()
    try:
        rows = db.list_entries(conn, args.limit)
    finally:
        conn.close()

    if not rows:
        print("（还没有记录）")
        return

    _print_table(
        ("ID", "日期", "金额", "分类", "说明"),
        [
            (str(r["id"]), r["date"], format_amount(r["amount_cents"]),
             r["category"], r["description"])
            for r in rows
        ],
    )


def cmd_stats(args) -> None:
    month = _parse_month(args.month)

    conn, _ = _open_db()
    try:
        rows = db.stats_by_category(conn, month)
    finally:
        conn.close()

    if not rows:
        print(f"{month} 没有记录")
        return

    print(f"月份：{month}")
    _print_table(
        ("分类", "笔数", "合计（元）"),
        [
            (r["category"], str(r["cnt"]), format_amount(r["total_cents"]))
            for r in rows
        ],
    )
    total_cnt = sum(r["cnt"] for r in rows)
    total_cents = sum(r["total_cents"] for r in rows)
    print(f"总计：{total_cnt} 笔，{format_amount(total_cents)} 元")


def cmd_export(args) -> None:
    month = _validate_month(args.month) if args.month is not None else None

    conn, _ = _open_db()
    try:
        rows = db.fetch_for_export(conn, month)
    finally:
        conn.close()

    csv_text = _rows_to_csv(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8", newline="") as f:
            f.write(csv_text)
    else:
        try:
            sys.stdout.write(csv_text)
        except UnicodeEncodeError:
            sys.stdout.buffer.write(csv_text.encode("utf-8"))


def cmd_delete(args) -> None:
    conn, _ = _open_db()
    try:
        entry = db.get_entry(conn, args.id)
        if entry is None:
            raise SystemExit(f"记录不存在：#{args.id}")

        print(
            f"将删除：#{entry['id']}  {entry['date']}  "
            f"{format_amount(entry['amount_cents'])} 元  "
            f"[{entry['category']}]  {entry['description']}"
        )
        if not args.yes:
            answer = input("确认删除？(y/N) ")
            if answer.strip().lower() not in ("y", "yes"):
                print("已取消")
                return

        db.delete_entry(conn, args.id)
    finally:
        conn.close()

    print(f"已删除 #{args.id}")


def cmd_edit(args) -> None:
    if (
        args.amount is None
        and args.category is None
        and args.desc is None
        and args.date is None
    ):
        raise SystemExit("请至少指定一个要更新的字段（--amount/--category/--desc/--date）")

    fields = {}
    if args.amount is not None:
        fields["amount_cents"] = _parse_amount(args.amount)
    if args.category is not None:
        fields["category"] = _validate_category(args.category)
    if args.desc is not None:
        fields["description"] = args.desc.strip()
    if args.date is not None:
        fields["date"] = _parse_date(args.date)

    conn, _ = _open_db()
    try:
        if db.get_entry(conn, args.id) is None:
            raise SystemExit(f"记录不存在：#{args.id}")
        db.update_entry(conn, args.id, **fields)
        entry = db.get_entry(conn, args.id)
    finally:
        conn.close()

    print(
        f"已更新 #{entry['id']}  {entry['date']}  "
        f"{format_amount(entry['amount_cents'])} 元  "
        f"[{entry['category']}]  {entry['description']}"
    )


def _rows_to_csv(rows) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(("日期", "金额", "分类", "说明"))
    for r in rows:
        writer.writerow((
            r["date"],
            format_amount(r["amount_cents"]),
            r["category"],
            r["description"],
        ))
    return "﻿" + buf.getvalue()


# ---------------------------------------------------------------------------
# 输出辅助
# ---------------------------------------------------------------------------

def _display_width(s: str) -> int:
    """按终端显示宽度计算字符串宽度（中文等宽字符按 2 列）。"""
    w = 0
    for ch in s:
        w += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return w


def _pad(s: str, width: int) -> str:
    return s + " " * max(0, width - _display_width(s))


def _print_table(headers, rows) -> None:
    matrix = [list(headers)] + [list(r) for r in rows]
    ncols = len(headers)
    widths = [
        max(_display_width(matrix[i][c]) for i in range(len(matrix))) + 2
        for c in range(ncols)
    ]

    def render(row):
        return "".join(_pad(row[c], widths[c]) for c in range(ncols)).rstrip()

    print(render(matrix[0]))
    print("-" * sum(widths))
    for row in matrix[1:]:
        print(render(row))


def main(argv=None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
