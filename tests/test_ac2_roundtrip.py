"""AC2：导入后再导出的 xlsx 与原文件数据逐格一致。"""

from quote_rules import read_workbook_bytes
from tests.conftest import GOOD_ROWS, HEADER


def _cells_equal(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return float(a) == float(b)
    return a == b


def test_roundtrip_cell_by_cell(imported):
    store, version_id = imported
    exported = read_workbook_bytes(store.export_xlsx(version_id))
    assert exported["sheet"] == "报价规则"
    assert exported["header"] == HEADER
    assert len(exported["rows"]) == len(GOOD_ROWS)
    for i, row in enumerate(GOOD_ROWS):
        for j, value in enumerate(row):
            assert _cells_equal(exported["rows"][i][j], value), (
                f"第 {i + 2} 行 {HEADER[j]} 不一致：原值 {value!r}，导出值 "
                f"{exported['rows'][i][j]!r}"
            )


def test_roundtrip_preserves_row_order(imported):
    store, version_id = imported
    exported = read_workbook_bytes(store.export_xlsx(version_id))
    codes = [row[0] for row in exported["rows"]]
    assert codes == ["QR-001", "QR-002", "QR-003"]


def test_roundtrip_preserves_numbers_and_dates(imported):
    store, version_id = imported
    exported = read_workbook_bytes(store.export_xlsx(version_id))
    assert float(exported["rows"][1][2]) == 350.5
    assert exported["rows"][0][4] == "2026-01-01"
    assert exported["rows"][2][3] == "USD"


def test_exported_bytes_reimport_clean(store, good_xlsx):
    first = store.import_xlsx(good_xlsx)
    exported_bytes = store.export_xlsx(first["version_id"])
    second = store.import_xlsx(exported_bytes)
    assert second["errors"] == []
    assert second["version_id"] == "v2"


def test_roundtrip_after_update_draft(imported):
    store, version_id = imported
    changed = [list(r) for r in GOOD_ROWS]
    changed[0][2] = 1300.0
    store.update_version(version_id, HEADER, changed)
    exported = read_workbook_bytes(store.export_xlsx(version_id))
    assert float(exported["rows"][0][2]) == 1300.0
    assert exported["rows"][1] == GOOD_ROWS[1] or _cells_equal(
        exported["rows"][1][2], GOOD_ROWS[1][2]
    )


def test_import_does_not_mutate_source_bytes(store, good_xlsx):
    before = bytes(good_xlsx)
    store.import_xlsx(good_xlsx)
    assert bytes(good_xlsx) == before
