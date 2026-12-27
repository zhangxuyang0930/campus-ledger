# 交接记录

- 更新时间：2026-12-27
- 更新者（工具 + 模型）：Claude Code（deepseek-flash）
- 分支和所基于的提交：feat/cli @ b33b034（feat: 新增 edit 命令（任务 2.6）），工作区干净，无未提交改动
- 相关提交（按时间）：455bbab（merge: M1 数据层，tag `m1`）→ 5e86892（2.1 add）→ bb4da15（2.2 list）→ 77f4307（wip，stats 先写测试）→ 8a9b511（docs 交接）→ 6151a33（2.3 stats）→ 9005a51（2.4 export）→ 6c5dcab（2.5 delete）→ b33b034（2.6 edit）
- 分支：`feat/cli`（当前分支）、`feat/data-layer`、`main`；tag：`m1`（里程碑 1 数据层）

## 1. 现在做到哪

- 里程碑 1（数据层）全部完成：`categories.py` / `money.py` / `db.py` 均有实现与测试。
- 里程碑 2（CLI）六个子命令 **全部完成** 并已分别提交（2.3–2.6 都在本次交接前完成）：
  - `campus_ledger/cli.py` 里 `build_parser()` 已注册 `add` / `list` / `stats` / `export` / `delete` / `edit`。
  - 对应处理函数：`cmd_add` / `cmd_list` / `cmd_stats` / `cmd_export` / `cmd_delete` / `cmd_edit`，辅助函数 `_parse_amount` / `_validate_category` / `_parse_date` / `_validate_month` / `_parse_month` / `_open_db` / `_rows_to_csv` / `_print_table`。
  - 本次新增的 `stats`（2.3）、`export`（2.4）、`delete`（2.5）、`edit`（2.6）实现都只改了 `campus_ledger/cli.py`，没有改测试和其他模块；`docs/plan.md` 的 2.3–2.6 都已勾选 `[x]`。
- `tests/test_cli.py` 里原先失败的四条先写测试 `test_stats_monthly`、`test_export_month`、`test_delete`、`test_edit_amount` 现已全部通过。
- 里程碑 3 尚未开始：`ledger.py` 与 `campus_ledger/__main__.py` 两个运行入口、端到端测试、README、`.gitignore` 补全都还没做。目前只能用 `python -c "from campus_ledger.cli import main; main([...])"` 调用，或直接 `python -m campus_ledger`（若已存在则未验证）。

## 2. 下一步（按顺序，写到能直接照做）

### 2.1 先做“任务 6 的复查”（主模型接手第一步）

1. 看代码差异并对照 `docs/spec.md`：
   ```bash
   git diff m1...feat/cli -- campus_ledger/cli.py
   git diff m1...feat/cli --stat
   ```
   逐条核对 `docs/spec.md` 7.1–7.6 的签名、输出格式、边界行为。注意 `m1` 是里程碑 1 的 tag。
2. 用临时数据库亲自跑八条边界命令（不要碰真实 `~/.campus-ledger/ledger.db`；Git Bash 下示例）：
   ```bash
   TMPDB=$(mktemp -u /tmp/ledger-review-XXXX.db)
   export CAMPUS_LEDGER_DB="$TMPDB"
   ./.venv/Scripts/python -c "from campus_ledger.cli import main; main(['stats','--month','2026-13'])"
   ./.venv/Scripts/python -c "from campus_ledger.cli import main; main(['stats','--month','2026-1'])"
   ./.venv/Scripts/python -c "from campus_ledger.cli import main; main(['stats','--month','2020-01'])"
   ./.venv/Scripts/python -c "from campus_ledger.cli import main; main(['list','--limit','0'])"
   ./.venv/Scripts/python -c "from campus_ledger.cli import main; main(['list','--limit','abc'])"
   ./.venv/Scripts/python -c "from campus_ledger.cli import main; main(['add','0','午饭'])"
   ./.venv/Scripts/python -c "from campus_ledger.cli import main; main(['add','1.234','午饭'])"
   ./.venv/Scripts/python -c "from campus_ledger.cli import main; main(['add','5','午饭','--date','2026-02-30'])"
   rm -f "$TMPDB"
   ```
   每条都应以非零退出码退出并给出中文错误（`stats --month 2020-01` 是合法月份，应正常打印 `2020-01 没有记录` 并退出码 0）。逐条预期：
   - `stats --month 2026-13` → `月份格式不正确：'2026-13'，应为 YYYY-MM`
   - `stats --month 2026-1` → 同上（`_validate_month` 要求长度为 7，`2026-1` 被拒绝）
   - `stats --month 2020-01` → 打印 `2020-01 没有记录`
   - `list --limit 0` → `--limit 必须 >= 1`
   - `list --limit abc` → **argparse 自带的英文报错** `invalid int value: 'abc'`（退出码 2）；`docs/spec.md` 第 6 节要求中文错误，这里可能不符合 spec，复查时请判断是否要改（见第 6、7 节）
   - `add 0 午饭` → `金额必须大于 0`（金额先于分类校验，所以这里不会报分类错）
   - `add 1.234 午饭` → `金额格式不正确：'1.234'`
   - `add 5 午饭 --date 2026-02-30` → 因 `cmd_add` 校验顺序为 金额 → 分类 → 日期，且 `午饭` 不是预设分类，实际会先报 `无效分类：'午饭'...`；若要真正验证日期边界，改用 `main(['add','5','餐饮','--date','2026-02-30'])` → `日期格式不正确：'2026-02-30'，应为 YYYY-MM-DD`。复查时请留意这一点。
   - 另外：`docs/spec.md` 的 list 只定义了 `--limit`，没有 `-n`；当前实现也未注册 `-n`（`main(['list','-n','0'])` 会由 argparse 报 `unrecognized arguments`，退出码 2）。若复查要求 `-n`，需先向用户确认（见第 7 节）。
3. 复查若有问题，先向用户确认再改；无问题再从 2.2 继续。

### 2.2 然后按 docs/plan.md 继续里程碑 3

1. 任务 3.1 运行入口：新增 `campus_ledger/__main__.py`（调用 `cli.main()`）与根目录 `ledger.py`（同样调用 `cli.main()`），补 `.gitignore`（忽略 `.venv/`、`__pycache__/`、`ledger.db`）。验证两种入口各跑 `add` + `list` 输出一致。
2. 任务 3.2 端到端测试：在 `tests/test_cli.py` 用 `tmp_path` + `CAMPUS_LEDGER_DB` + `capsys` 串起 add→list→stats→export→edit→delete。
3. 任务 3.3 最终验收：全量测试 + 临时库手动走一遍；确认无第三方依赖。
4. 任务 3.4 README。

## 3. 怎么验证

- 全量测试（本次实测 2026-12-27）：`./.venv/Scripts/python -m pytest -q` → `34 passed in 1.41s`，无失败、无跳过。
- 单测重点：`tests/test_cli.py` 中 `test_stats_monthly`、`test_export_month`、`test_delete`、`test_edit_amount` 四条先写测试均已通过。
- 手动冒烟（本次已用临时 `CAMPUS_LEDGER_DB` 跑过）：
  - `stats --month 2026-11`（两笔餐饮 + 一笔交通）：输出与 spec 7.3 一致，降序、总计 `3 笔，23.00 元`；`stats --month 2026-10` 打印 `2026-10 没有记录`；`stats --month 2026-13` 报中文错误退出。
  - `export --month 2026-11`：stdout 带 UTF-8 BOM，表头 `日期,金额,分类,说明`，两行记录按日期升序；`--output` 文件开头三字节为 `ef bb bf`。
  - `delete`：mock `input` 返回 `n` 打印 `已取消` 且记录保留；返回 `y` 打印 `已删除 #1`；删除不存在 id 报 `记录不存在：#1`。
  - `edit`：只改 `--amount 15` 输出 `已更新 #1  2026-12-09  15.00 元  [餐饮]  午饭`；同时改 `--category/--desc/--date` 生效且其他字段不变；无字段、id 不存在、金额 0、非法分类、非法日期均中文报错退出。
- 运行入口命令：`ledger.py` / `__main__.py` 尚未实现（任务 3.1），当前用 `python -c "from campus_ledger.cli import main; main([...])"` 冒烟。

## 4. 已定的决定（不要推翻，有异议先问）

- 金额以「分」存整数 `amount_cents`，显示时用 `money.format_amount` 换成元；只记开销、金额恒为正。
- 分类固定八个（餐饮、交通、学习、娱乐、购物、日用、医疗、其他），只接受预设值，不接受自由输入。
- 校验逻辑集中在 `cli.py` 的辅助函数，报错用中文 + `raise SystemExit("说明")`（非零退出）。
- 测试数据库一律用 pytest `tmp_path` + `monkeypatch.setenv("CAMPUS_LEDGER_DB", ...)`，不碰真实账本。
- 新功能先写测试、再写实现。
- 数据库路径优先环境变量 `CAMPUS_LEDGER_DB`，否则 `~/.campus-ledger/ledger.db`。
- 数据层函数都接收 `sqlite3.Connection` 参数，方便测试注入临时库。
- 不引入第三方运行时依赖；确实需要时先问。
- 月份校验：必须是 7 位 `YYYY-MM`、年份 >= 1、月份 1–12；非法时统一报 `月份格式不正确：'...'，应为 YYYY-MM`。`stats` 省略 `--month` 时用 `date.today().strftime("%Y-%m")`；`export` 省略 `--month` 表示全部。
- `stats` 输出依赖 `db.stats_by_category()` 的 `ORDER BY total_cents DESC`，CLI 不再重排；总计用全部行 `cnt` 与 `total_cents` 求和。
- `export` 的 `_rows_to_csv(rows)` 返回带 BOM（`﻿` 前缀）+ `\n` 换行的完整 CSV 文本；写文件用 `encoding="utf-8"`（BOM 已在字符串里）；stdout 直接写该文本，遇 `UnicodeEncodeError`（如 cp936 控制台）回退用 `sys.stdout.buffer.write(text.encode("utf-8"))`。
- `delete`/`edit` 的 `id` 由 argparse `type=int` 解析；记录不存在统一报 `记录不存在：#<id>`。
- `delete` 确认输入 `y`/`yes`（去空格、不区分大小写）才删除，其余打印 `已取消`。
- `edit` 只更新传入字段，`--desc` 会 `.strip()`；字段校验通过后才查 id 是否存在；无任何字段时先报错退出。

## 5. 试过但不行的路

- 无。（2.3–2.6 均按测试和 spec 一次实现通过，未出现走不通的路线。）

## 6. 已知问题

- **未验证 / 覆盖不足**：
  - `list --limit abc`（以及 `delete abc`、`edit abc ...` 等非整数 id）由 argparse 直接报英文错误（退出码 2），不符合 spec 第 6 节“参数非法中文错误”的严格表述；本次未修改 argparse 行为（与已有 `list --limit` 的 `type=int` 写法一致）。
  - 末尾列出的边界命令中 `stats --month 2020-01`、`stats --month 2026-1`、`list --limit abc`、`add 0 午饭`、`add 1.234 午饭`、`add 5 午饭 --date 2026-02-30` 尚未由本次实现者逐条实跑（测试里只覆盖了 `test_stats_monthly` 等正路径；`2026-13`、`2026-01 无记录`、`2026-13` 以外只跑过 `stats --month 2026-13`）。因此交接后由主模型按 2.1 亲自复跑。
  - `stats` 省略 `--month`（默认当月）未在本次手动验证；`export` 省略 `--month`（导出全部）与 `export --month` 非法值报错路径未在本次手动验证（仅依赖 db 层测试与代码阅读）。
  - `export --output` 写入失败（如目录不存在、无权限）未处理，会抛 Python `OSError` 栈而非中文报错；未验证。
  - `export` 在不带 `--output` 且 Windows 控制台编码为 cp936 时的 stdout 回退分支（`sys.stdout.buffer.write`）未在真实 cp936 终端验证；仅验证了 UTF-8 环境（Git Bash）下输出带 BOM。若回退触发是否可能部分先输出再抛错也未验证（按 TextIOWrapper 行为推测不会，但未实测）。
  - `delete` 交互确认只通过 `unittest.mock.patch('builtins.input')` 验证了 `n` 和 `y`；真实终端输入、空输入、`YES` 大写等未逐一手测。确认提示行 `确认删除？(y/N) ` 末尾带空格且不换行，与 spec 示例的排版细节未严格比对。
  - `edit --desc` 带首尾空格、多词说明、`--desc ""` 空串未单独测试；只测试了普通单词组合。
  - `stats` 中合计金额相同（并列）的分类顺序未定义/未额外排序，受 SQLite 返回顺序影响；spec 只要求按合计降序，未验证并列情况。
  - `delete` 输出中说明为空串时会留下行尾空格，属显示细节，未处理。
- 无失败测试。全量测试当前 `34 passed`。

## 7. 待确认的事

- `list` 是否需要支持 `-n` 别名？`docs/spec.md` 7.2 只写了 `--limit`，当前未实现 `-n`；若主模型复查想按 `list -n 0` 验证，需先问用户。
- `list --limit abc` / 非整数 `id` 的英文 argparse 报错是否要改成中文（按规范“参数非法时中文错误”可能有争议），改动会影响已有 `list` 写法，需先问用户。
- `export` 的 BOM 是否要求 stdout 也带？当前实现 stdout 与 `--output` 文件都带 BOM（与 spec “CSV 文本…带 UTF-8 BOM”一致）；若有工具消费 stdout 不需要 BOM 需用户确认。
- `add 5 午饭 --date 2026-02-30` 中 `午饭` 作为分类非法，校验顺序导致先报分类错；是否要调整校验顺序或改用合法分类测试日期边界，需复查时确认（目前按“金额→分类→日期”顺序）。
- `edit` 当字段非法且 id 不存在时优先报字段错（先校验再查库）；spec 未规定错误优先级，如用户有预期请确认。
- 任务 6 复查中的“任务 6”具体对应 `docs/plan.md` 哪一条（当前 plan.md 只到 3.4，没有编号 6）需向用户确认；按本次交办内容理解为对 2.3–2.6 实现做整体复查。
