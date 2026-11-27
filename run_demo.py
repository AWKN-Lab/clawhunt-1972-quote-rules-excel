"""跑一遍四条验收标准对应的核心动作并打印结果（演示用，无断言门禁）。"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from quote_rules import (  # noqa: E402
    REQUIRED_COLUMNS,
    ConflictError,
    QuoteRuleStore,
    build_workbook_bytes,
    read_workbook_bytes,
)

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
]


def main() -> int:
    store = QuoteRuleStore()

    bad = store.import_xlsx(build_workbook_bytes(HEADER, BAD_ROWS))
    print(f"AC1 错误清单：{len(bad['errors'])} 条，导入后版本数：{store.version_count()}")
    for e in bad["errors"]:
        print(f"  sheet={e['sheet']} 行号={e['row']} 列名={e['column']}：{e['message']}")

    ok = store.import_xlsx(build_workbook_bytes(HEADER, GOOD_ROWS))
    exported = read_workbook_bytes(store.export_xlsx(ok["version_id"]))
    same = all(
        exported["rows"][i][j] == GOOD_ROWS[i][j]
        for i in range(len(GOOD_ROWS))
        for j in range(len(HEADER))
    )
    print(f"AC2 导入后再导出逐格一致：{same}")

    v1 = ok["version_id"]
    store.publish(v1, "2026-01-01")
    v2 = store.import_xlsx(build_workbook_bytes(HEADER, GOOD_ROWS))["version_id"]
    store.publish(v2, "2026-02-01")
    print(
        f"AC3 旧版本 effective_to={store.get_version(v1)['effective_to']}，"
        f"新版本 effective_from={store.get_version(v2)['effective_from']}"
    )

    try:
        store.update_version(v1, HEADER, GOOD_ROWS)
        print("AC4 修改已发布版本：未抛错（不符合预期）")
        return 1
    except ConflictError as exc:
        print(f"AC4 修改已发布版本返回 {exc.status_code}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
