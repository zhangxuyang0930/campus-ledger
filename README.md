# campus-ledger（校园记账本）

给大学生用的轻量命令行记账工具，用来记录日常开销。命令短、上手快、统计清晰、数据放在本地自己手里。

- 只用 **Python 标准库 + SQLite**，无第三方运行时依赖。
- 金额以「分」存成整数，全程整数运算、无浮点误差。
- 分类固定八个：餐饮、交通、学习、娱乐、购物、日用、医疗、其他。
- 数据默认存在 `~/.campus-ledger/ledger.db`，可用环境变量 `CAMPUS_LEDGER_DB` 覆盖到任意路径。

## 环境要求

- Python 3.10+（开发时使用 Python 3.15）
- 测试依赖 pytest（见 `requirements-dev.txt`）

## 安装步骤

在项目根目录建虚拟环境并装测试依赖（Windows 下 PowerShell 与 Git Bash 都可用）：

```bash
# Windows PowerShell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
```

```bash
# Windows Git Bash（与 PowerShell 相同的路径写法）
python -m venv .venv
./.venv/Scripts/python -m pip install -r requirements-dev.txt
```

```bash
# macOS / Linux（把 Scripts 换成 bin）
python -m venv .venv
./.venv/bin/python -m pip install -r requirements-dev.txt
```

## 运行方式

两种等价入口：

```bash
python -m campus_ledger <命令> [参数]
python ledger.py <命令> [参数]
```

下文示例统一用 `.venv/Scripts/python ledger.py`（macOS / Linux 换成 `.venv/bin/python`）。

## 命令说明

### add — 记一笔

```
add <金额> <分类> [说明...] [--date YYYY-MM-DD]
```

金额单位是元（支持两位小数），分类必须是预设之一，`--date` 省略时默认今天。

```bash
$ .venv/Scripts/python ledger.py add 12.5 餐饮 午饭 和舍友
已记录 #1  2026-12-27  12.50 元  [餐饮]  午饭 和舍友

$ .venv/Scripts/python ledger.py add 3 交通 公交 --date 2026-11-15
已记录 #2  2026-11-15  3.00 元  [交通]  公交
```

分类非法时报中文错误并退出：

```bash
$ .venv/Scripts/python ledger.py add 5 不存在 x
无效分类：'不存在'，可选：餐饮、交通、学习、娱乐、购物、日用、医疗、其他
```

### list — 列出最近的记录

```
list [--limit N]
```

默认显示最近 10 条，按日期倒序（最新在前）。

```bash
$ .venv/Scripts/python ledger.py list
ID  日期        金额   分类  说明
------------------------------------------
1   2026-12-27  12.50  餐饮  午饭 和舍友
2   2026-11-15  3.00   交通  公交
```

空账本会打印：

```bash
$ .venv/Scripts/python ledger.py list
（还没有记录）
```

### stats — 按月按分类统计

```
stats [--month YYYY-MM]
```

按分类汇总笔数与合计，按合计金额降序，最后一行总计；`--month` 省略时统计当月。

```bash
$ .venv/Scripts/python ledger.py stats --month 2026-11
月份：2026-11
分类  笔数  合计（元）
------------------------
交通  1     3.00
总计：1 笔，3.00 元

$ .venv/Scripts/python ledger.py stats
月份：2026-12
分类  笔数  合计（元）
------------------------
餐饮  1     12.50
总计：1 笔，12.50 元
```

### export — 导出 CSV

```
export [--month YYYY-MM] [--output FILE]
```

`--month` 省略导出全部；`--output` 省略打印到 stdout。输出带 UTF-8 BOM，Excel 打开中文不乱码。

```bash
$ .venv/Scripts/python ledger.py export --month 2026-11
日期,金额,分类,说明
2026-11-15,3.00,交通,公交
```

写文件：

```bash
$ .venv/Scripts/python ledger.py export --month 2026-11 --output 2026-11.csv
```

### edit — 编辑某条记录

```
edit <id> [--amount 元] [--category 分类] [--desc 说明] [--date YYYY-MM-DD]
```

只更新传入的字段，打印更新后的完整记录。

```bash
$ .venv/Scripts/python ledger.py edit 2 --amount 15
已更新 #2  2026-11-15  15.00 元  [交通]  公交
```

### delete — 删除某条记录

```
delete <id> [--yes]
```

不加 `--yes` 会先打印目标记录并等待确认，输入 `y`/`yes` 才删除：

```bash
$ .venv/Scripts/python ledger.py delete 2
将删除：#2  2026-11-15  15.00 元  [交通]  公交
确认删除？(y/N) n
已取消
```

加 `--yes` 直接删除：

```bash
$ .venv/Scripts/python ledger.py delete 2 --yes
将删除：#2  2026-11-15  15.00 元  [交通]  公交
已删除 #2
```

## 怎么跑测试

```bash
# Windows PowerShell / Git Bash
./.venv/Scripts/python -m pytest -q

# macOS / Linux
./.venv/bin/python -m pytest -q
```
