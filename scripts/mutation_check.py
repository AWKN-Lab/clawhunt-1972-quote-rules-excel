#!/usr/bin/env python3
"""变异自证：证明 AC1 单价校验测试与 AC4 已发布 409 测试真能抓住回归。

- A 相：原样全量 pytest，全过。
- B 相 M1：复制一份仓，把单价校验 `if not _is_valid_price(price):` 改成
  `if False:`（只改这一处），跑
  tests/test_ac1_error_list.py::test_error_list_has_sheet_row_column，
  该测试必须变红，且变红原因必须是错误清单不再含单价错误。
- B 相 M2：复制一份仓，把 update_version 里已发布判定改成恒假
  （只改这一处），跑
  tests/test_ac4_conflict.py::test_update_published_returns_409，
  该测试必须变红，且变红原因必须是修改已发布版本未抛 409。
- C 相：原样全量 pytest 再跑一遍，全过；并核对 store.py SHA256
  变异前后一致（变异只动复制件，不动本仓）。

变异实验只在临时目录里做，不改本仓任何文件。
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "src" / "quote_rules" / "store.py"

M1_ANCHOR = "            if not _is_valid_price(price):\n"
M1_REPLACEMENT = "            if False:  # MUTATED: 单价校验被禁用\n"
M2_ANCHOR = (
    '        if version["status"] == "published":\n'
    '            raise ConflictError(f"版本 {version_id} 已发布，不可修改")\n'
)
M2_REPLACEMENT = (
    '        if False:  # MUTATED: 已发布版本 409 守卫被禁用\n'
    '            raise ConflictError(f"版本 {version_id} 已发布，不可修改")\n'
)

TMP_BASE = Path(os.environ.get("CLAWHUNT_TMPDIR", Path.home() / ".cache" / "clawhunt-tmp"))
TMP_BASE.mkdir(parents=True, exist_ok=True)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pick_py() -> str:
    for cand in (ROOT / ".venv" / "bin" / "python", Path(sys.executable)):
        try:
            proc = subprocess.run(
                [str(cand), "-c", "import pytest, openpyxl"],
                capture_output=True, timeout=30,
            )
            if proc.returncode == 0:
                return str(cand)
        except (OSError, subprocess.SubprocessError):
            continue
    return sys.executable


def run(cmd, cwd):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(Path(cwd) / "src") + os.pathsep + env.get("PYTHONPATH", "")
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, env=env)
    return proc.returncode, proc.stdout + proc.stderr


def mutate_and_test(py, anchor, replacement, test_node, expect_fragment):
    with tempfile.TemporaryDirectory(prefix="1972-mutation-", dir=str(TMP_BASE)) as tmp:
        copy = Path(tmp) / "repo"
        shutil.copytree(
            ROOT, copy,
            ignore=shutil.ignore_patterns(".venv", "__pycache__", ".pytest_cache", "evidence"),
        )
        target = copy / "src" / "quote_rules" / "store.py"
        text = target.read_text(encoding="utf-8")
        assert anchor in text, f"变异锚点行未找到：{anchor!r}"
        target.write_text(text.replace(anchor, replacement, 1), encoding="utf-8")
        code, out = run([py, "-m", "pytest", "-q", test_node], copy)
        print(out, end="")
        print(f"变异相 exit={code}")
        if code == 0:
            print("MUTATION CHECK: FAIL（变异后目标测试仍全过，测试抓不住回归）")
            return 1
        if expect_fragment not in out:
            print(f"MUTATION CHECK: FAIL（变异后失败原因不是目标断言，缺片段：{expect_fragment}）")
            return 1
        print(f"变异相确认：目标测试因目标断言变红（{expect_fragment}）")
        return 0


def main() -> int:
    py = pick_py()
    before = sha256(TARGET)
    print(f"store.py sha256 before: {before}")

    print("=== PHASE A: 原样全量 pytest ===")
    code_a, out_a = run([py, "-m", "pytest", "-q"], ROOT)
    print(out_a, end="")
    print(f"PHASE A exit={code_a}")
    if code_a != 0:
        print("MUTATION CHECK: FAIL（A 相原样测试未全过）")
        return 1

    print("=== PHASE B M1: 变异（禁用单价校验）跑单价错误测试 ===")
    if mutate_and_test(py, M1_ANCHOR, M1_REPLACEMENT,
                       "tests/test_ac1_error_list.py::test_error_list_has_sheet_row_column",
                       "test_error_list_has_sheet_row_column"):
        return 1

    print("=== PHASE B M2: 变异（禁用已发布 409 守卫）跑已发布修改测试 ===")
    if mutate_and_test(py, M2_ANCHOR, M2_REPLACEMENT,
                       "tests/test_ac4_conflict.py::test_update_published_returns_409",
                       "test_update_published_returns_409"):
        return 1

    print("=== PHASE C: 原样全量 pytest 再跑一遍 + SHA256 核对 ===")
    code_c, out_c = run([py, "-m", "pytest", "-q"], ROOT)
    print(out_c, end="")
    print(f"PHASE C exit={code_c}")
    if code_c != 0:
        print("MUTATION CHECK: FAIL（C 相原样测试未全过）")
        return 1
    after = sha256(TARGET)
    print(f"store.py sha256 after: {after}")
    if after != before:
        print("MUTATION CHECK: FAIL（本仓 store.py 在变异实验中被改动）")
        return 1
    print("MUTATION CHECK: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
