"""共享测试数据：固定表头与三行有效报价规则（无随机数）。"""

import pytest

from quote_rules import REQUIRED_COLUMNS, QuoteRuleStore, build_workbook_bytes

HEADER = REQUIRED_COLUMNS

GOOD_ROWS = [
    ["QR-001", "会员年费", 1200.0, "CNY", "2026-01-01"],
    ["QR-002", "场地租赁", 350.5, "CNY", "2026-01-01"],
    ["QR-003", "培训课程", 99.0, "USD", "2026-01-01"],
]


@pytest.fixture
def store():
    return QuoteRuleStore()


@pytest.fixture
def good_xlsx():
    return build_workbook_bytes(HEADER, GOOD_ROWS)


@pytest.fixture
def imported(store, good_xlsx):
    result = store.import_xlsx(good_xlsx)
    assert result["errors"] == []
    return store, result["version_id"]
