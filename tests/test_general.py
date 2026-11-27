"""通用行为：差异对比、校验边界、版本与审计。"""

import pytest

from quote_rules import build_workbook_bytes
from tests.conftest import GOOD_ROWS, HEADER


def test_diff_detects_changed_price_cell(store, good_xlsx):
    v1 = store.import_xlsx(good_xlsx)["version_id"]
    changed = [list(r) for r in GOOD_ROWS]
    changed[1][2] = 380.0
    v2 = store.import_xlsx(build_workbook_bytes(HEADER, changed))["version_id"]
    diffs = store.diff_versions(v1, v2)
    assert diffs == [
        {"row": "QR-002", "column": "单价", "old": 350.5, "new": 380.0}
    ]


def test_diff_empty_for_identical_versions(store, good_xlsx):
    v1 = store.import_xlsx(good_xlsx)["version_id"]
    v2 = store.import_xlsx(good_xlsx)["version_id"]
    assert store.diff_versions(v1, v2) == []


def test_diff_reports_added_and_removed_rows(store, good_xlsx):
    v1 = store.import_xlsx(good_xlsx)["version_id"]
    fewer = GOOD_ROWS[:2]
    v2 = store.import_xlsx(build_workbook_bytes(HEADER, fewer))["version_id"]
    diffs = store.diff_versions(v1, v2)
    assert {"row": "QR-003", "column": "(整行)", "old": "删除行", "new": None} in diffs


def test_invalid_currency_rejected(store):
    rows = [list(r) for r in GOOD_ROWS]
    rows[0][3] = "EUR"
    result = store.import_xlsx(build_workbook_bytes(HEADER, rows))
    assert result["version_id"] is None
    assert any(e["column"] == "币种" for e in result["errors"])


def test_zero_price_rejected(store):
    rows = [list(r) for r in GOOD_ROWS]
    rows[0][2] = 0
    result = store.import_xlsx(build_workbook_bytes(HEADER, rows))
    assert result["version_id"] is None
    assert any(e["column"] == "单价" for e in result["errors"])


def test_unknown_version_raises_key_error(store):
    with pytest.raises(KeyError):
        store.get_version("v99")
    with pytest.raises(KeyError):
        store.export_xlsx("v99")


def test_publish_bad_date_rejected(imported):
    store, version_id = imported
    with pytest.raises(ValueError):
        store.publish(version_id, "2026-02-30")


def test_audit_records_import_and_publish(imported):
    store, version_id = imported
    store.publish(version_id, "2026-01-01")
    actions = [(a["action"], a["version_id"]) for a in store.audit]
    assert ("import", version_id) in actions
    assert ("publish", version_id) in actions


def test_version_ids_are_sequential(store, good_xlsx):
    assert store.import_xlsx(good_xlsx)["version_id"] == "v1"
    assert store.import_xlsx(good_xlsx)["version_id"] == "v2"
    assert store.version_count() == 2
