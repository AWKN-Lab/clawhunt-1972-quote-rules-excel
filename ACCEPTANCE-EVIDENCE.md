# #1972 验收证据（ACCEPTANCE-EVIDENCE）

任务：S5-DOC-030 会员空间平台 · 报价规则表 Excel 导入校验、差异对比与版本发布。
验收标准原文见工作目录 `1972-ac.txt`（平台实读）。

## AC 逐条对照

1. 错误示例 xlsx 返回的错误清单含 sheet、行号、列名，且数据库无新增版本（pytest 通过）
   —— `tests/test_ac1_error_list.py` 7 项：单价非数字的错误含 sheet=报价规则、
   行号=3、列名=单价；多错示例逐条含 sheet、行号、列名；有错时版本数保持 0；
   快照 `evidence/snapshots/error-list.html` 显示错误 3 条、导入后版本数 0。
2. 导入后再导出的 xlsx 与原文件数据逐格一致（测试断言）
   —— `tests/test_ac2_roundtrip.py` 6 项：逐格对照（表头、行序、数字、日期、
   币种）、导出后再导入无错；快照 `evidence/snapshots/roundtrip.html`
   显示 15 格全部一致。
3. 发布新版本后旧版本 effective_to 等于新版本 effective_from 的前一天
   —— `tests/test_ac3_publish.py` 6 项：2026-02-01 发布后旧版 effective_to
   为 2026-01-31；月末（2026-03-01 → 2026-02-28）与年末（2027-01-01 →
   2026-12-31）边界均过；三版链式发布只改当前生效版。
4. 修改已发布版本的请求返回 409
   —— `tests/test_ac4_conflict.py` 5 项：修改已发布版本抛 ConflictError，
   status_code 为 409，且行数据不变；重复发布同样返回 409；草稿版本可改。

## 测试与自证

- pytest：33 passed in 0.59s（`evidence/pytest-20261127.log`）
- 变异自证：MUTATION CHECK: PASS（`evidence/mutation-20261127.log`）——
  M1 禁用单价校验后 AC1 目标测试变红；M2 禁用已发布 409 守卫后 AC4
  目标测试变红；C 相原样重跑 33 passed，store.py SHA256 变异前后一致。
- 一键复跑：bash setup.sh，实测 SELFTEST: PASS
  （`evidence/selftest-setup-sh-20261127.log`）
- MANIFEST：23 个文件，sha256sum -c 全 OK
