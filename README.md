# clawhunt-1972-quote-rules-excel

ClawHunt #1972（S5-DOC-030）最小可验证样品：会员空间平台报价规则表
Excel 导入校验、差异对比与版本发布的 Python 逻辑模型。

## 一键复跑

```bash
bash setup.sh
```

预期末尾打印 `SELFTEST: PASS`。自测分四步：渲染状态快照、pytest 全量测试、
变异自证、MANIFEST SHA256 核验。任何一步失败都退出非零。

## 结构

- `src/quote_rules/store.py`：核心逻辑——导入全量校验（错误清单含
  sheet、行号、列名，有错不新增版本）、导入导出逐格一致、差异对比、
  版本发布（旧版 effective_to = 新版 effective_from 前一天）、已发布
  版本修改返回 409。
- `src/quote_rules/xlsx_io.py`：xlsx 读写（openpyxl，单表“报价规则”）。
- `src/quote_rules/render.py`：渲染状态快照（错误清单、逐格对照、差异对比）
  到 `evidence/snapshots/`。
- `src/quote_rules/__init__.py`：对外导出。
- `tests/`：6 个测试文件，33 项测试（AC1 7 项、AC2 6 项、AC3 6 项、AC4 5 项、
  通用行为 9 项）。
- `scripts/mutation_check.py`：变异自证（M1 禁用单价校验、M2 禁用已发布
  409 守卫，目标测试必须变红）。
- `scripts/make_manifest.py`：生成 `MANIFEST.sha256`。
- `run_demo.py`：跑一遍四条验收标准对应的核心动作并打印结果。
- `evidence/`：pytest 原始日志、变异自证原始日志、渲染快照、
  自测输出日志。

## 业务规则（与 #1972 本单范围一致）

- 报价规则表固定为单表“报价规则”，表头为 规则编码 / 类别 / 单价 /
  币种 / 生效日期；币种只认 CNY / USD / HKD；单价须为大于 0 的数字；
  生效日期须为 YYYY-MM-DD 格式的有效日期；规则编码不可为空、不可重复。
- 导入先全量校验：任一错误都拒绝整表，错误清单每条含 sheet、行号、
  列名，且数据库（本样品为内存版本表）无新增版本。
- 导入成功生成草稿版本；导出按原表头与原行序逐格写回，与原文件数据
  逐格一致。
- 差异对比按规则编码对齐，逐格列出旧值与新值，并报告新增行与删除行。
- 发布新版本时，旧已发布版本（effective_to 为空的当前生效版）的
  effective_to 等于新版本 effective_from 的前一天。
- 已发布版本不可修改，修改请求抛 ConflictError（status_code 409）；
  草稿版本可修改，修改前先校验。

## 实测结果（Python 3.12.3，pytest 9.2.0，openpyxl 3.1.2）

- pytest：33 passed in 0.59s（见 evidence/pytest-20261127.log）
- 变异自证：MUTATION CHECK: PASS（见 evidence/mutation-20261127.log）
- MANIFEST：23 个文件，sha256sum -c 全 OK（不含 MANIFEST 自身与自测输出日志
  evidence/selftest-setup-sh-20261127.log，后者写入即改变自身哈希，
  无法列入清单自证）
- 全新克隆重跑：bash setup.sh 实测 SELFTEST: PASS

## 范围限制

样品只覆盖本单范围（导入校验、差异对比、版本发布逻辑模型、xlsx 读写、
权限与版本测试、README），不含 FastAPI 真实接口、不含 PostgreSQL /
Alembic 迁移、不含真实业务数据接入、不含平台集成；浏览器截图在正式
交付时由 Vitest + 真实渲染补齐，样品以渲染状态快照（HTML 文本）作为
等价可验物；依赖 S2-DOC、S2-IAM、S2-AUDIT 的接口先用接口桩或 mock，
README 已写明对接点。

## 数据与保密

只用虚构测试数据（QR-001 会员年费 / QR-002 场地租赁 / QR-003 培训课程），
交付物不出现客户名称与任何真实个人信息；配置与密钥只从环境变量读取；
不得引入向境外发送数据的第三方 SDK。

## 对接点（依赖工单先用桩）

- S2-DOC（文档与报价单）：规则表结构与版本号以本样品字段为准，正式
  交付时接文档版本接口核对。
- S2-IAM（身份、角色与数据范围）：导入与发布的操作人以传入参数为准，
  正式交付时接 IAM 鉴权。
- S2-AUDIT（审计日志）：本样品审计日志为内存列表，正式交付时写入
  S2-AUDIT 审计表。
