import pytest

from campus_ledger import cli, db


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "ledger.db"
    monkeypatch.setenv("CAMPUS_LEDGER_DB", str(path))
    return path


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
