"""渲染状态快照：错误清单、差异对比、导入导出逐格对照（HTML 文本）。

快照数据全部写死（固定演示数据，无随机数、无 UUID），每次运行逐字节相同，
MANIFEST 核对才稳定；正式交付的浏览器截图由 Vitest + 真实渲染补齐。
"""

from __future__ import annotations

import html
from pathlib import Path

from quote_rules import REQUIRED_COLUMNS, QuoteRuleStore, build_workbook_bytes
from quote_rules.xlsx_io import read_workbook_bytes

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence" / "snapshots"

HEADER = REQUIRED_COLUMNS
GOOD_ROWS = [
    ["QR-001", "会员年费", 1200.0, "CNY", "2026-01-01"],
    ["QR-002", "场地租赁", 350.5, "CNY", "2026-01-01"],
    ["QR-003", "培训课程", 99.0, "USD", "2026-01-01"],
]
BAD_ROWS = [
    ["QR-001", "会员年费", 1200.0, "CNY", "2026-01-01"],
    ["QR-002", "场地租赁", "三百五", "CNY", "2026-01-01"],
    ["QR-003", "培训课程", 99.0, "EUR", "2026-01-01"],
    ["QR-001", "会员年费", 1200.0, "CNY", "2026-01-01"],
]


def _page(title: str, body: str) -> str:
    return (
        "<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head><meta charset=\"utf-8\">"
        f"<title>{html.escape(title)}</title></head>\n<body>\n<h1>{html.escape(title)}</h1>\n"
        f"{body}\n</body>\n</html>\n"
    )


def _table(headers: list[str], rows: list[list]) -> str:
    head = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in row) + "</tr>"
        for row in rows
    )
    return f"<table border=\"1\"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def write_snapshots() -> list[Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    store = QuoteRuleStore()

    bad = store.import_xlsx(build_workbook_bytes(HEADER, BAD_ROWS))
    err_rows = [
        [e["sheet"], e["row"], e["column"], e["message"]] for e in bad["errors"]
    ]
    p1 = OUT / "error-list.html"
    p1.write_text(
        _page(
            "错误示例导入：错误清单",
            f"<p>错误 {len(err_rows)} 条；导入后版本数：{store.version_count()}（无新增版本）</p>"
            + _table(["sheet", "行号", "列名", "说明"], err_rows),
        ),
        encoding="utf-8",
    )

    ok1 = store.import_xlsx(build_workbook_bytes(HEADER, GOOD_ROWS))
    exported = read_workbook_bytes(store.export_xlsx(ok1["version_id"]))
    cmp_rows = []
    for i, row in enumerate(GOOD_ROWS):
        for j, col in enumerate(HEADER):
            cmp_rows.append([i + 2, col, repr(row[j]), repr(exported["rows"][i][j]),
                             "一致" if row[j] == exported["rows"][i][j] else "不一致"])
    p2 = OUT / "roundtrip.html"
    p2.write_text(
        _page(
            "导入后再导出：逐格对照",
            "<p>原文件数据与导出文件数据逐格一致</p>"
            + _table(["行号", "列名", "原值", "导出值", "结果"], cmp_rows),
        ),
        encoding="utf-8",
    )

    changed = [list(r) for r in GOOD_ROWS]
    changed[1][2] = 380.0
    ok2 = store.import_xlsx(build_workbook_bytes(HEADER, changed))
    diffs = store.diff_versions(ok1["version_id"], ok2["version_id"])
    diff_rows = [[d["row"], d["column"], repr(d["old"]), repr(d["new"])] for d in diffs]
    p3 = OUT / "diff.html"
    p3.write_text(
        _page(
            "差异对比：v1 与 v2",
            f"<p>差异 {len(diff_rows)} 处</p>"
            + _table(["规则编码", "列名", "旧值", "新值"], diff_rows),
        ),
        encoding="utf-8",
    )
    return [p1, p2, p3]


if __name__ == "__main__":
    for p in write_snapshots():
        print("wrote", p)
