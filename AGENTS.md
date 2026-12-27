# campus-ledger（校园记账本）

命令行记账工具，给大学生记日常开销。只用 Python 标准库和 SQLite，测试用 pytest。

## 常用命令

- 跑全部测试：`./.venv/Scripts/python -m pytest -q`
- 运行：`./.venv/Scripts/python ledger.py --help` 或 `./.venv/Scripts/python -m campus_ledger --help`
- 安装依赖：`./.venv/Scripts/python -m pip install -r requirements-dev.txt`
- 上面的写法在 PowerShell 和 Git Bash 里都能用；macOS / Linux 把 `Scripts` 换成 `bin`

## 目录

- `campus_ledger/cli.py`：argparse 参数解析和六个子命令（add/list/stats/export/delete/edit），只负责解析、校验输入和打印
- `campus_ledger/db.py`：所有数据库读写；数据库路径优先取环境变量 `CAMPUS_LEDGER_DB`，否则是 `~/.campus-ledger/ledger.db`
- `campus_ledger/money.py`：金额在「元」的文本和「分」的整数之间转换
- `campus_ledger/categories.py`：预设分类常量和校验
- `campus_ledger/__main__.py`、`ledger.py`：两个运行入口
- `tests/`：pytest 测试；数据库一律用 `tmp_path` 和 `CAMPUS_LEDGER_DB`，不碰真实账本
- `docs/spec.md` 需求，`docs/plan.md` 计划，`docs/HANDOFF.md` 当前进度

## 约定

- 金额以「分」为单位存成整数（`amount_cents`），显示时再换算成元
- 分类只接受预设的八个：餐饮、交通、学习、娱乐、购物、日用、医疗、其他
- 不引入第三方运行时依赖；确实需要时先问我
- 用户输入有误时用中文报错并以非零退出码退出（现有写法是 `raise SystemExit("说明")`），校验逻辑集中在 `cli.py` 的辅助函数里
- 新功能先写测试，再写实现
- 测试里的数据库一律用 pytest 的 `tmp_path`，不要读写真实账本
- 代码注释和提交信息用中文

## 工作流程

1. 开工先读 `docs/HANDOFF.md`
2. 一次只做 `docs/plan.md` 里的一个小任务，做完把它勾掉
3. 改完跑全部测试，全部通过才算完成
4. 收工或我说"交接"时，更新 `docs/HANDOFF.md`

## 不要做

- 不要执行 `git push --force`、`git reset --hard`、删除分支；需要时先问我
- 不要改 `docs/spec.md` 里的需求；觉得需求有问题就告诉我
- 不要把密钥、`.env`、`*.db` 提交进仓库
