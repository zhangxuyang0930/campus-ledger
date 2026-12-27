import pytest

from campus_ledger import db


@pytest.fixture
def conn(tmp_path):
    c = db.get_conn(tmp_path / "test.db")
    yield c
    c.close()


def test_add_and_list_order(conn):
    db.add_entry(conn, 1250, "餐饮", "午饭", "2026-12-08")
    db.add_entry(conn, 300, "交通", "公交", "2026-12-09")
    rows = db.list_entries(conn, 10)
    assert [r["id"] for r in rows] == [2, 1]
    assert rows[0]["amount_cents"] == 300


def test_list_limit(conn):
    for i in range(5):
        db.add_entry(conn, 100, "餐饮", f"t{i}", "2026-12-01")
    assert len(db.list_entries(conn, 2)) == 2
