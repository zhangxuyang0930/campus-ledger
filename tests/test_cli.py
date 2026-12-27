import pytest

from campus_ledger import cli, db


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "ledger.db"
    monkeypatch.setenv("CAMPUS_LEDGER_DB", str(path))
    return path


def _first_id(path):
    conn = db.get_conn(path)
    try:
        row = db.list_entries(conn, 1)[0]
    finally:
        conn.close()
    return row["id"]


def test_add_then_list(db_path, capsys):
    cli.main(["add", "12.5", "餐饮", "午饭", "和舍友"])
    cli.main(["list"])
    out = capsys.readouterr().out
    assert "12.50" in out
    assert "餐饮" in out
    assert "午饭 和舍友" in out


def test_add_invalid_category(db_path):
    with pytest.raises(SystemExit):
        cli.main(["add", "10", "不存在", "x"])


def test_add_invalid_amount(db_path):
    with pytest.raises(SystemExit):
        cli.main(["add", "-5", "餐饮", "x"])


@pytest.mark.parametrize(
    "bad_date",
    ["20260215", "2026-W50-1", "2026-02-30", "2026-13-01"],
)
def test_add_rejects_invalid_date(db_path, bad_date):
    with pytest.raises(SystemExit):
        cli.main(["add", "5", "餐饮", "--date", bad_date])
    conn = db.get_conn(db_path)
    try:
        assert db.list_entries(conn, 10) == []
    finally:
        conn.close()


def test_stats_monthly(db_path, capsys):
    cli.main(["add", "12.5", "餐饮", "午饭", "--date", "2026-11-01"])
    cli.main(["add", "3", "交通", "公交", "--date", "2026-11-02"])
    cli.main(["stats", "--month", "2026-11"])
    out = capsys.readouterr().out
    assert "餐饮" in out
    assert "交通" in out
    assert "15.50" in out  # 总计


def test_export_month(db_path, capsys):
    cli.main(["add", "12.5", "餐饮", "午饭", "--date", "2026-11-01"])
    cli.main(["export", "--month", "2026-11"])
    out = capsys.readouterr().out
    assert "日期,金额,分类,说明" in out
    assert "12.50" in out
    assert "餐饮" in out


def test_edit_amount(db_path, capsys):
    cli.main(["add", "10", "餐饮", "午饭"])
    eid = _first_id(db_path)
    cli.main(["edit", str(eid), "--amount", "15"])
    cli.main(["list"])
    out = capsys.readouterr().out
    assert "15.00" in out


def test_delete(db_path, capsys):
    cli.main(["add", "10", "餐饮", "午饭"])
    eid = _first_id(db_path)
    cli.main(["delete", str(eid), "--yes"])
    capsys.readouterr()  # 清掉 add/delete 的输出
    cli.main(["list"])
    out = capsys.readouterr().out
    assert "午饭" not in out
    assert "（还没有记录）" in out


def test_end_to_end_flow(db_path, capsys):
    cli.main(["add", "12.5", "餐饮", "午饭", "--date", "2026-11-01"])
    cli.main(["add", "3", "交通", "公交", "--date", "2026-11-02"])

    cli.main(["list"])
    out = capsys.readouterr().out
    assert "12.50" in out
    assert "餐饮" in out
    assert "午饭" in out

    cli.main(["stats", "--month", "2026-11"])
    out = capsys.readouterr().out
    assert "餐饮" in out
    assert "交通" in out
    assert "15.50" in out

    cli.main(["export", "--month", "2026-11"])
    out = capsys.readouterr().out
    assert "日期,金额,分类,说明" in out
    assert "12.50" in out
    assert "餐饮" in out

    eid = _first_id(db_path)  # 日期较新的「公交」
    cli.main(["edit", str(eid), "--amount", "15"])
    cli.main(["list"])
    out = capsys.readouterr().out
    assert "15.00" in out

    cli.main(["delete", str(eid), "--yes"])
    capsys.readouterr()  # 清掉 delete 的确认输出
    cli.main(["list"])
    out = capsys.readouterr().out
    assert "公交" not in out
    assert "午饭" in out
