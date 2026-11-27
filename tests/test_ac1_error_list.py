"""AC1：错误示例 xlsx 返回的错误清单含 sheet、行号、列名，且数据库无新增版本。"""

from quote_rules import REQUIRED_COLUMNS, build_workbook_bytes
from tests.conftest import GOOD_ROWS, HEADER


def _bad_xlsx(rows):
    return build_workbook_bytes(HEADER, rows)


def test_error_list_has_sheet_row_column(store):
    rows = [list(r) for r in GOOD_ROWS]
    rows[1][2] = "三百五"  # 单价不是数字
    result = store.import_xlsx(_bad_xlsx(rows))
    assert result["version_id"] is None
    assert len(result["errors"]) == 1
    err = result["errors"][0]
    assert err["sheet"] == "报价规则"
    assert err["row"] == 3  # 第 2 行数据行（表头为第 1 行）
    assert err["column"] == "单价"


def test_error_list_covers_each_bad_cell(store):
    rows = [
        ["QR-001", "会员年费", 1200.0, "CNY", "2026-01-01"],
        ["QR-002", "场地租赁", "三百五", "CNY", "2026-01-01"],
        ["QR-003", "培训课程", 99.0, "EUR", "2026-01-01"],
        ["QR-001", "会员年费", 1200.0, "CNY", "2026-01-01"],
    ]
    result = store.import_xlsx(_bad_xlsx(rows))
    assert result["version_id"] is None
    by_col = {(e["row"], e["column"]) for e in result["errors"]}
    assert (3, "单价") in by_col
    assert (4, "币种") in by_col
    assert (5, "规则编码") in by_col  # 重复编码
    for e in result["errors"]:
        assert e["sheet"] and isinstance(e["row"], int) and e["column"]


def test_no_new_version_on_error(store):
    assert store.version_count() == 0
    rows = [list(r) for r in GOOD_ROWS]
    rows[0][4] = "2026-13-40"  # 无效日期
    result = store.import_xlsx(_bad_xlsx(rows))
    assert result["errors"]
    assert result["version_id"] is None
    assert store.version_count() == 0


def test_missing_column_reported_with_column_name(store):
    header = ["规则编码", "类别", "单价", "币种"]  # 缺 生效日期
    data = build_workbook_bytes(header, [r[:4] for r in GOOD_ROWS])
    result = store.import_xlsx(data)
    assert result["version_id"] is None
    assert any(e["column"] == "生效日期" for e in result["errors"])
    assert store.version_count() == 0


def test_missing_sheet_reported(store):
    from openpyxl import Workbook
    import io

    wb = Workbook()
    ws = wb.active
    ws.title = "其他表"
    ws.append(REQUIRED_COLUMNS)
    buf = io.BytesIO()
    wb.save(buf)
    result = store.import_xlsx(buf.getvalue())
    assert result["version_id"] is None
    assert result["errors"][0]["sheet"] == "报价规则"
    assert store.version_count() == 0


def test_empty_rule_code_reported(store):
    rows = [list(r) for r in GOOD_ROWS]
    rows[2][0] = ""
    result = store.import_xlsx(_bad_xlsx(rows))
    assert result["version_id"] is None
    assert any(e["row"] == 4 and e["column"] == "规则编码" for e in result["errors"])
    assert store.version_count() == 0


def test_error_does_not_block_later_good_import(store):
    rows = [list(r) for r in GOOD_ROWS]
    rows[0][2] = -5  # 单价须大于 0
    assert store.import_xlsx(_bad_xlsx(rows))["errors"]
    assert store.version_count() == 0
    ok = store.import_xlsx(_bad_xlsx(GOOD_ROWS))
    assert ok["errors"] == []
    assert ok["version_id"] == "v1"
    assert store.version_count() == 1
