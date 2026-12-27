from campus_ledger.categories import CATEGORIES, is_valid


def test_categories_nonempty():
    assert CATEGORIES


def test_valid_category():
    assert is_valid("餐饮")


def test_invalid_category():
    assert not is_valid("吃饭")
    assert not is_valid("")
