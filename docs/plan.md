# campus-ledger 实现计划

每个小任务做完后，把对应条目的 `[ ]` 改成 `[x]`。拆解原则：每个小任务「一次对话能做完」，且自带可执行的验证方式。验证统一用仓库根目录的 `.venv`：

```bash
.venv/Scripts/python.exe -m pytest <文件> -q     # 跑测试
.venv/Scripts/python.exe ledger.py <命令> ...     # 手动冒烟
```

---

## 里程碑 1：数据层（先把可测试的核心逻辑做出来）

> 目标：不写任何命令行，先把分类、金额、数据库三块纯逻辑做完，各自有单元测试。CLI 在里程碑 2 再接入。

- [x] **1.1 分类模块** `campus_ledger/categories.py`
  - 产出：`CATEGORIES` 常量元组 + `is_valid(category) -> bool`。
  - 验证：`tests/test_categories.py` 覆盖合法/非法分类，`pytest tests/test_categories.py -q` 通过。

- [x] **1.2 金额模块** `campus_ledger/money.py`
  - 产出：`parse_amount(s) -> int`（元→分）、`format_amount(cents) -> str`（分→元字符串）。
  - 边界务必覆盖：整数、一位/两位小数、前导零、前后空格；拒绝空/非数字/`<=0`/超过两位小数/负号/科学计数法。
  - 验证：`tests/test_money.py` 用 `parametrize` 覆盖上述边界，`pytest tests/test_money.py -q` 通过。

- [x] **1.3 建表 + 基础查询** `campus_ledger/db.py`（上）
  - 产出：`resolve_db_path()`、`get_conn()`、`init_db()`、`add_entry()`、`list_entries()`、`get_entry()`。
  - 验证：`tests/test_db.py` 里用 `tmp_path` 建临时库，覆盖 add→list 排序（`date DESC, id DESC`）、`--limit`、按 id 取单条；`pytest tests/test_db.py -q` 通过。

- [x] **1.4 变更与统计** `campus_ledger/db.py`（下）
  - 产出：`update_entry()`（只更新指定字段）、`delete_entry()`、`stats_by_category()`（按月过滤 + GROUP BY + 降序）、`fetch_for_export()`（全部/按月）。
  - 验证：扩展 `tests/test_db.py`，覆盖「update 只改传入字段」「delete 幂等（删不存在返回 False）」「stats 排除其他月份」「导出按月筛选」；全量通过。

---

## 里程碑 2：命令行界面（把数据层接上 argparse）

> 目标：六个子命令逐条实现，每条都能在终端手动跑通。

- [x] **2.1 骨架 + add 命令** `campus_ledger/cli.py`
  - 产出：`build_parser()`（subparsers）+ `cmd_add()`，含金额/分类/日期校验与中文报错。
  - 验证：`python ledger.py add 12.5 餐饮 午饭 和舍友` 打印 `已记录 #1 ...`；`python ledger.py add 5 不存在 x` 报错并列出可选分类（非零退出）。

- [x] **2.2 list 命令**
  - 产出：`cmd_list()` + 中文等宽表格输出（`_display_width`/`_print_table`）。
  - 验证：`python ledger.py list` 打印表头 + 记录，中文列对齐；空库打印 `（还没有记录）`；`--limit 0` 报错。

- [x] **2.3 stats 命令**
  - 产出：`cmd_stats()`，默认当月、`--month` 指定。
  - 验证：`python ledger.py stats --month 2026-11` 按金额降序列出分类并打印总计；无记录月份打印 `<月> 没有记录`。

- [x] **2.4 export 命令**
  - 产出：`cmd_export()` + `_rows_to_csv()`（表头、元字符串金额、UTF-8 BOM）。
  - 验证：`python ledger.py export --month 2026-11` 输出表头 + 记录；`--output out.csv` 生成文件，用 Excel/文本打开中文不乱码。

- [ ] **2.5 delete 命令**
  - 产出：`cmd_delete()`，默认 `input()` 确认、`--yes` 跳过。
  - 验证：`python ledger.py delete 1` 先打印目标并询问，`y` 删除、`n` 取消；`delete 1 --yes` 直接删；id 不存在报错。

- [ ] **2.6 edit 命令**
  - 产出：`cmd_edit()`，只更新指定字段，至少给一个字段。
  - 验证：`python ledger.py edit 1 --amount 15` 后 `list` 金额变 15.00、其他字段不变；不给字段报错；id 不存在报错。

---

## 里程碑 3：入口、端到端测试与收尾

> 目标：打通两种运行方式，用端到端测试锁住整条链路，写 README，做最终验收。

- [ ] **3.1 运行入口**
  - 产出：`campus_ledger/__main__.py`（`python -m campus_ledger`）+ 根目录 `ledger.py`（`python ledger.py`）+ 完善 `.gitignore`（忽略 `.venv/`、`__pycache__/`、`ledger.db`）。
  - 验证：两种方式各跑一遍 `add` + `list`，输出一致。

- [ ] **3.2 端到端 CLI 测试** `tests/test_cli.py`
  - 产出：用 `monkeypatch.setenv("CAMPUS_LEDGER_DB", tmp)` + `capsys` 跑完整链路：add→list→stats→export→edit→delete。
  - 验证：`pytest tests/test_cli.py -q` 通过，且全程不碰真实 `~/.campus-ledger`。

- [ ] **3.3 最终验收**
  - 验证：全量 `pytest -q` 通过（无失败、无跳过）；临时 `CAMPUS_LEDGER_DB` 下依次跑 add（今天 + 补记）→ list → stats（当月/指定月）→ export（stdout/文件）→ edit → delete，输出符合 spec.md；确认代码只用标准库（`grep -R import` 无第三方依赖）。

- [ ] **3.4 README 使用说明** `README.md`
  - 产出：安装步骤（建虚拟环境、装 pytest）、两种运行方式、六个命令的用法与示例（示例输出取自实际运行）、怎么跑测试。
  - 验证：全新克隆后只照 README 操作能安装、跑测试并通过示例命令。
