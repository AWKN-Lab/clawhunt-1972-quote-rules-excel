"""报价规则表：导入校验、差异对比与版本发布（内存模型）。

业务规则（与 #1972 本单范围一致）：
- 报价规则表固定为单表 "报价规则"，表头为 规则编码 / 类别 / 单价 / 币种 / 生效日期。
- 导入先全量校验：任一错误都拒绝整表，错误清单每条含 sheet、行号、列名，
  且数据库（本样品为内存版本表）无新增版本。
- 导入成功生成草稿版本；导出按原表头与原行序逐格写回。
- 发布新版本时，旧已发布版本的 effective_to 等于新版本 effective_from 的前一天。
- 已发布版本不可修改，修改请求抛 ConflictError（status_code 409）。
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from .xlsx_io import SHEET_NAME, build_workbook_bytes, read_workbook_bytes

REQUIRED_COLUMNS = ["规则编码", "类别", "单价", "币种", "生效日期"]
ALLOWED_CURRENCIES = {"CNY", "USD", "HKD"}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ConflictError(Exception):
    """已发布版本被修改时抛出；status_code 409。"""

    def __init__(self, message: str):
        super().__init__(message)
        self.status_code = 409


def _is_valid_price(value) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and value > 0
    )


def _is_valid_date(value) -> bool:
    if not isinstance(value, str) or not _DATE_RE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


class QuoteRuleStore:
    """内存版本表：versions 按 id 顺序保存；audit 记每次发布与修改。"""

    def __init__(self):
        self.versions: dict[str, dict] = {}
        self.audit: list[dict] = []
        self._counter = 0

    def version_count(self) -> int:
        return len(self.versions)

    def get_version(self, version_id: str) -> dict:
        if version_id not in self.versions:
            raise KeyError(f"未知版本：{version_id}")
        return self.versions[version_id]

    # -- 校验 ---------------------------------------------------------------
    def _validate_rows(self, header: list[str], rows: list[list]) -> list[dict]:
        errors: list[dict] = []
        missing = [c for c in REQUIRED_COLUMNS if c not in header]
        for col in missing:
            errors.append({
                "sheet": SHEET_NAME, "row": 1, "column": col,
                "message": f"缺少必填列：{col}",
            })
        if missing:
            return errors
        idx = {col: header.index(col) for col in REQUIRED_COLUMNS}
        seen_codes: set[str] = set()
        for i, row in enumerate(rows):
            excel_row = i + 2  # 第 1 行是表头，数据从第 2 行起
            code = row[idx["规则编码"]] if idx["规则编码"] < len(row) else None
            if code is None or str(code).strip() == "":
                errors.append({
                    "sheet": SHEET_NAME, "row": excel_row, "column": "规则编码",
                    "message": "规则编码不能为空",
                })
            elif str(code) in seen_codes:
                errors.append({
                    "sheet": SHEET_NAME, "row": excel_row, "column": "规则编码",
                    "message": f"规则编码重复：{code}",
                })
            else:
                seen_codes.add(str(code))
            category = row[idx["类别"]] if idx["类别"] < len(row) else None
            if category is None or str(category).strip() == "":
                errors.append({
                    "sheet": SHEET_NAME, "row": excel_row, "column": "类别",
                    "message": "类别不能为空",
                })
            price = row[idx["单价"]] if idx["单价"] < len(row) else None
            if not _is_valid_price(price):
                errors.append({
                    "sheet": SHEET_NAME, "row": excel_row, "column": "单价",
                    "message": "单价须为大于 0 的数字",
                })
            currency = row[idx["币种"]] if idx["币种"] < len(row) else None
            if currency not in ALLOWED_CURRENCIES:
                errors.append({
                    "sheet": SHEET_NAME, "row": excel_row, "column": "币种",
                    "message": f"币种须为 CNY / USD / HKD 之一，当前为：{currency}",
                })
            eff = row[idx["生效日期"]] if idx["生效日期"] < len(row) else None
            if not _is_valid_date(eff):
                errors.append({
                    "sheet": SHEET_NAME, "row": excel_row, "column": "生效日期",
                    "message": "生效日期须为 YYYY-MM-DD 格式的有效日期",
                })
        return errors

    # -- 导入 / 导出 ---------------------------------------------------------
    def import_xlsx(self, data: bytes) -> dict:
        """导入 xlsx：有错返回错误清单且不新增版本；无错生成草稿版本。"""
        parsed = read_workbook_bytes(data)
        if parsed["sheet"] is None:
            return {
                "errors": [{
                    "sheet": SHEET_NAME, "row": 0, "column": "(缺表)",
                    "message": "工作簿缺少报价规则表",
                }],
                "version_id": None,
            }
        errors = self._validate_rows(parsed["header"], parsed["rows"])
        if errors:
            return {"errors": errors, "version_id": None}
        self._counter += 1
        version_id = f"v{self._counter}"
        rows = [
            {col: row[parsed["header"].index(col)] for col in REQUIRED_COLUMNS}
            for row in parsed["rows"]
        ]
        self.versions[version_id] = {
            "id": version_id, "status": "draft", "rows": rows,
            "effective_from": None, "effective_to": None,
        }
        self.audit.append({"action": "import", "version_id": version_id})
        return {"errors": [], "version_id": version_id}

    def export_xlsx(self, version_id: str) -> bytes:
        """把指定版本的规则逐格写回 xlsx（原表头、原行序）。"""
        version = self.get_version(version_id)
        rows = [[row[col] for col in REQUIRED_COLUMNS] for row in version["rows"]]
        return build_workbook_bytes(REQUIRED_COLUMNS, rows)

    # -- 差异对比 -------------------------------------------------------------
    def diff_versions(self, old_id: str, new_id: str) -> list[dict]:
        """逐格对比两个版本：按规则编码对齐，返回每处差异 {row, column, old, new}。"""
        old = {str(r["规则编码"]): r for r in self.get_version(old_id)["rows"]}
        new = {str(r["规则编码"]): r for r in self.get_version(new_id)["rows"]}
        diffs: list[dict] = []
        for code in sorted(set(old) | set(new)):
            if code not in old:
                diffs.append({"row": code, "column": "(整行)", "old": None, "new": "新增行"})
            elif code not in new:
                diffs.append({"row": code, "column": "(整行)", "old": "删除行", "new": None})
            else:
                for col in REQUIRED_COLUMNS:
                    if old[code][col] != new[code][col]:
                        diffs.append({
                            "row": code, "column": col,
                            "old": old[code][col], "new": new[code][col],
                        })
        return diffs

    # -- 版本发布 / 修改 -------------------------------------------------------
    def publish(self, version_id: str, effective_from: str) -> dict:
        """发布版本：旧已发布版本的 effective_to = 新 effective_from 的前一天。"""
        if not _is_valid_date(effective_from):
            raise ValueError("effective_from 须为 YYYY-MM-DD 格式的有效日期")
        new_from = _parse_date(effective_from)
        version = self.get_version(version_id)
        if version["status"] == "published":
            raise ConflictError(f"版本 {version_id} 已发布，不可重复发布")
        for other in self.versions.values():
            if (
                other["status"] == "published"
                and other["id"] != version_id
                and other["effective_to"] is None
            ):
                other["effective_to"] = (new_from - timedelta(days=1)).isoformat()
        version["status"] = "published"
        version["effective_from"] = effective_from
        self.audit.append({
            "action": "publish", "version_id": version_id,
            "effective_from": effective_from,
        })
        return version

    def update_version(self, version_id: str, header: list[str], rows: list[list]) -> dict:
        """修改版本内容：已发布版本抛 ConflictError（409）；草稿版本先校验再替换。"""
        version = self.get_version(version_id)
        if version["status"] == "published":
            raise ConflictError(f"版本 {version_id} 已发布，不可修改")
        errors = self._validate_rows(header, rows)
        if errors:
            raise ValueError(f"修改内容校验失败：{errors}")
        version["rows"] = [
            {col: row[header.index(col)] for col in REQUIRED_COLUMNS}
            for row in rows
        ]
        self.audit.append({"action": "update", "version_id": version_id})
        return version
