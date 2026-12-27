import pytest

from campus_ledger import cli, db


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "ledger.db"
    monkeypatch.setenv("CAMPUS_LEDGER_DB", str(path))
    return path


def test_add_invalid_category(db_path):
    with pytest.raises(SystemExit):
        cli.main(["add", "10", "不存在", "x"])


def test_add_invalid_amount(db_path):
    with pytest.raises(SystemExit):
        cli.main(["add", "-5", "餐饮", "x"])
