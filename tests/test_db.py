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


def test_stats_by_category_filters_month(conn):
    db.add_entry(conn, 1250, "餐饮", "午饭", "2026-12-08")
    db.add_entry(conn, 300, "交通", "公交", "2026-12-09")
    db.add_entry(conn, 200, "交通", "地铁", "2026-11-15")  # 不同月，应被排除
    rows = db.stats_by_category(conn, "2026-12")
    by_cat = {r["category"]: r for r in rows}
    assert len(rows) == 2
    assert by_cat["餐饮"]["total_cents"] == 1250
    assert by_cat["餐饮"]["cnt"] == 1
    assert by_cat["交通"]["total_cents"] == 300


def test_update_only_specified(conn):
    eid = db.add_entry(conn, 1250, "餐饮", "午饭", "2026-12-08")
    db.update_entry(conn, eid, amount_cents=1500)
    row = db.get_entry(conn, eid)
    assert row["amount_cents"] == 1500
    assert row["category"] == "餐饮"
    assert row["description"] == "午饭"
    assert row["date"] == "2026-12-08"


def test_delete(conn):
    eid = db.add_entry(conn, 1250, "餐饮", "午饭", "2026-12-08")
    assert db.delete_entry(conn, eid) is True
    assert db.get_entry(conn, eid) is None
    assert db.delete_entry(conn, eid) is False


def test_fetch_for_export(conn):
    db.add_entry(conn, 1250, "餐饮", "午饭", "2026-12-08")
    db.add_entry(conn, 300, "交通", "公交", "2026-11-15")
    assert len(db.fetch_for_export(conn)) == 2
    month_rows = db.fetch_for_export(conn, "2026-11")
    assert len(month_rows) == 1
    assert month_rows[0]["category"] == "交通"
