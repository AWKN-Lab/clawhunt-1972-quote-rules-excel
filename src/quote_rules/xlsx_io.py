"""报价规则表 xlsx 读写（openpyxl，纯文件操作，无真实接口、无真实数据库）。"""

from __future__ import annotations

import io

from openpyxl import Workbook, load_workbook

SHEET_NAME = "报价规则"


def build_workbook_bytes(header: list, rows: list[list]) -> bytes:
    """按给定表头与数据行生成一个单表 xlsx，返回字节串。"""
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET_NAME
    ws.append(list(header))
    for row in rows:
        ws.append(list(row))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def read_workbook_bytes(data: bytes) -> dict:
    """读 xlsx 字节串，返回 {"sheet", "header", "rows"}；缺表时 sheet 为 None。"""
    wb = load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    if SHEET_NAME not in wb.sheetnames:
        return {"sheet": None, "header": [], "rows": []}
    ws = wb[SHEET_NAME]
    all_rows = [[cell.value for cell in row] for row in ws.iter_rows()]
    if not all_rows:
        return {"sheet": SHEET_NAME, "header": [], "rows": []}
    header = [("" if v is None else str(v)) for v in all_rows[0]]
    return {"sheet": SHEET_NAME, "header": header, "rows": all_rows[1:]}
