"""SQLite 存取层：建表与增删改查。

所有数据访问函数都接收一个 ``sqlite3.Connection`` 参数，便于测试时注入
临时库，而不触碰用户主目录下的真实账本。
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

DEFAULT_DIR_NAME = ".campus-ledger"
DEFAULT_DB_NAME = "ledger.db"
ENV_DB_PATH = "CAMPUS_LEDGER_DB"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    amount_cents INTEGER NOT NULL,
    description  TEXT    NOT NULL,
    category     TEXT    NOT NULL,
    date         TEXT    NOT NULL
);
"""


def resolve_db_path() -> Path:
    """返回数据库文件路径：优先环境变量 CAMPUS_LEDGER_DB，否则 ~/.campus-ledger/ledger.db。"""
    env = os.environ.get(ENV_DB_PATH)
    if env:
        return Path(env)
    return Path.home() / DEFAULT_DIR_NAME / DEFAULT_DB_NAME


def get_conn(db_path: Path) -> sqlite3.Connection:
    """打开（必要时创建）数据库连接并初始化表结构。"""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    init_db(conn)
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """建表（幂等）。"""
    conn.executescript(_SCHEMA)
    conn.commit()


def add_entry(conn: sqlite3.Connection, amount_cents: int, category: str,
              description: str, date: str) -> int:
    """新增一条流水，返回自增 id。"""
    cur = conn.execute(
        "INSERT INTO entries (amount_cents, category, description, date) "
        "VALUES (?, ?, ?, ?)",
        (amount_cents, category, description, date),
    )
    conn.commit()
    return cur.lastrowid


def list_entries(conn: sqlite3.Connection, limit: int = 10) -> list:
    """返回最近若干条记录，按日期倒序、同日内后录入的在前。"""
    cur = conn.execute(
        "SELECT id, amount_cents, category, description, date FROM entries "
        "ORDER BY date DESC, id DESC LIMIT ?",
        (limit,),
    )
    return cur.fetchall()


def get_entry(conn: sqlite3.Connection, entry_id: int) -> sqlite3.Row | None:
    """按 id 取一条记录，不存在返回 None。"""
    cur = conn.execute(
        "SELECT id, amount_cents, category, description, date FROM entries "
        "WHERE id = ?",
        (entry_id,),
    )
    return cur.fetchone()


def update_entry(conn: sqlite3.Connection, entry_id: int, **fields) -> None:
    """只更新传入的字段；字段键限于 amount_cents / category / description / date。"""
    allowed = {"amount_cents", "category", "description", "date"}
    updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
    if not updates:
        return
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    params = list(updates.values()) + [entry_id]
    conn.execute(f"UPDATE entries SET {set_clause} WHERE id = ?", params)
    conn.commit()


def delete_entry(conn: sqlite3.Connection, entry_id: int) -> bool:
    """删除一条记录，返回是否真的删除了。"""
    cur = conn.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
    conn.commit()
    return cur.rowcount > 0


def stats_by_category(conn: sqlite3.Connection, month: str) -> list:
    """按月按分类汇总，返回按合计金额降序的行（category, cnt, total_cents）。"""
    cur = conn.execute(
        "SELECT category, COUNT(*) AS cnt, SUM(amount_cents) AS total_cents "
        "FROM entries WHERE date LIKE ? "
        "GROUP BY category ORDER BY total_cents DESC",
        (month + "-%",),
    )
    return cur.fetchall()


def fetch_for_export(conn: sqlite3.Connection, month: str | None = None) -> list:
    """取用于导出的记录（date, amount_cents, category, description），按日期升序。"""
    if month:
        cur = conn.execute(
            "SELECT date, amount_cents, category, description FROM entries "
            "WHERE date LIKE ? ORDER BY date ASC, id ASC",
            (month + "-%",),
        )
    else:
        cur = conn.execute(
            "SELECT date, amount_cents, category, description FROM entries "
            "ORDER BY date ASC, id ASC"
        )
    return cur.fetchall()
