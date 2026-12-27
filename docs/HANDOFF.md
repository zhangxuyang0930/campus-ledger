# 交接记录

- 更新时间：2026-12-27
- 更新者（工具 + 模型）：Claude Code（deepseek-v4-pro）
- 分支和所基于的提交：feat/cli @ 77f4307（wip: 统计做到 2.3，测试已写、实现未开始）

## 1. 现在做到哪

- 里程碑 1（数据层）全部完成：`categories.py` / `money.py` / `db.py`（含 `stats_by_category`、`fetch_for_export`）均已实现并有测试。
- 里程碑 2 CLI 已完成任务 2.1 add（提交 5e86892）、2.2 list（提交 bb4da15）。`build_parser()` 目前只注册了 `add` 和 `list` 两个子命令。
- `tests/test_cli.py` 里已有任务 2.3 的先写测试 `test_stats_monthly`（随 wip 提交 `77f4307` 入库），它调用 `cli.main(["stats", "--month", "2026-11"])`，断言输出含「餐饮」「交通」和总计「15.50」。
- `campus_ledger/cli.py` 里还没有 `stats` 子命令和 `cmd_stats()`，所以这条新测试当前预期会失败。

## 2. 下一步（按顺序，写到能直接照做）

1. 在 `campus_ledger/cli.py` 的 `build_parser()` 里，仿照 `p_list` 增加 `stats` 子命令：
   - `p_stats = sub.add_parser("stats", help="按月按分类统计")`
   - `p_stats.add_argument("--month", help="月份 YYYY-MM，默认当月")`
   - `p_stats.set_defaults(func=cmd_stats)`
2. 实现 `cmd_stats(args)`（输出格式见 `docs/spec.md` 7.3）：
   - 月份默认当月：`date.today().strftime("%Y-%m")`；若 `args.month` 给了值，先校验格式 `YYYY-MM`（参考 `_parse_date` 的中文报错 + `raise SystemExit(...)` 写法，非法值如 `2026-13`、`abc` 报错退出）。
   - `conn, _ = _open_db()`；`rows = db.stats_by_category(conn, month)`；`finally: conn.close()`。
   - `rows` 为空时 `print(f"{month} 没有记录")` 并 return。
   - 否则先 `print(f"月份：{month}")`，用已有的 `_print_table` 输出表头 `("分类", "笔数", "合计（元）")`，行数据用 `(r["category"], str(r["cnt"]), format_amount(r["total_cents"]))`（`db.stats_by_category` 已按合计金额降序，无需再排）。
   - 最后打印总计：`总计：{总笔数} 笔，{format_amount(总金额分)} 元`（总计金额用 `format_amount` 转成两位小数，才能让断言 `"15.50" in out` 通过）。
3. 手动冒烟：`./.venv/Scripts/python.exe -c "from campus_ledger.cli import main; main(['stats','--month','2026-11'])"` 核对降序、总计；再跑无记录月份看是否打印 `<月> 没有记录`。（`ledger.py` / `__main__.py` 入口属任务 3.1、尚未添加，待添加入口后再改用 `./.venv/Scripts/python.exe ledger.py stats ...` 验证。）

## 3. 怎么验证

- 单测：`./.venv/Scripts/python.exe -m pytest tests/test_cli.py -q`，重点是 `test_stats_monthly` 从失败转为通过。
- 全量：`./.venv/Scripts/python.exe -m pytest -q`，应全部通过、无失败、无跳过。本次实测（2026-12-27）：`30 passed, 1 failed`，无跳过。
- 手动：`./.venv/Scripts/python.exe -c "from campus_ledger.cli import main; main(['stats'])"`（当月）与 `main(['stats','--month','2026-11'])`（指定月），对照 `docs/spec.md` 7.3。（`ledger.py` / `__main__.py` 入口属任务 3.1、尚未添加，待添加入口后再改用 `./.venv/Scripts/python.exe ledger.py stats ...`。）
- 本次实测唯一失败项：`tests/test_cli.py::test_stats_monthly`，报错 `SystemExit: 2`（`stats` 子命令未实现，argparse 报 invalid choice），详见「已知问题」。

## 4. 已定的决定（不要推翻，有异议先问）

- 金额以「分」存整数 `amount_cents`，显示时用 `money.format_amount` 换成元；只记开销、金额恒为正。
- 分类固定八个（餐饮、交通、学习、娱乐、购物、日用、医疗、其他），只接受预设值，不接受自由输入。
- 校验逻辑集中在 `cli.py` 的辅助函数，报错用中文 + `raise SystemExit("说明")`（非零退出）。
- 测试数据库一律用 pytest `tmp_path` + `monkeypatch.setenv("CAMPUS_LEDGER_DB", ...)`，不碰真实账本。
- 新功能先写测试、再写实现（`test_stats_monthly` 就是这么来的）。
- 数据库路径优先环境变量 `CAMPUS_LEDGER_DB`，否则 `~/.campus-ledger/ledger.db`。
- 数据层函数都接收 `sqlite3.Connection` 参数，方便测试注入临时库。
- 不引入第三方运行时依赖；确实需要时先问。

## 5. 试过但不行的路

- 无。stats 命令尚未开始实现，没有走弯路。

## 6. 已知问题

- `tests/test_cli.py` 的 `test_stats_monthly` 是已随 wip 提交入库的先写测试，而 `stats` 子命令还没实现，所以它当前会失败（argparse 找不到 `stats` 子命令会抛 `SystemExit`，该测试未捕获）。实现任务 2.3 后即恢复。
- 实测（2026-12-27）：全量 `./.venv/Scripts/python.exe -m pytest -q` 结果为 `30 passed, 1 failed`，唯一失败项 `tests/test_cli.py::test_stats_monthly`，报错 `SystemExit: 2`（即上一条：`stats` 未实现）。实现任务 2.3 后应恢复为全部通过。

## 7. 待确认的事

- 无（实现 stats 前先核对 `docs/spec.md` 7.3 的输出格式即可）。
