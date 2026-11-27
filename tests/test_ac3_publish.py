"""AC3：发布新版本后旧版本 effective_to 等于新版本 effective_from 的前一天。"""

from quote_rules import build_workbook_bytes
from tests.conftest import GOOD_ROWS, HEADER


def test_old_effective_to_is_day_before_new_from(store, good_xlsx):
    v1 = store.import_xlsx(good_xlsx)["version_id"]
    store.publish(v1, "2026-01-01")
    v2 = store.import_xlsx(good_xlsx)["version_id"]
    store.publish(v2, "2026-02-01")
    assert store.get_version(v1)["effective_to"] == "2026-01-31"
    assert store.get_version(v2)["effective_from"] == "2026-02-01"
    assert store.get_version(v2)["effective_to"] is None


def test_first_publish_has_no_effective_to(store, good_xlsx):
    v1 = store.import_xlsx(good_xlsx)["version_id"]
    published = store.publish(v1, "2026-01-01")
    assert published["status"] == "published"
    assert published["effective_from"] == "2026-01-01"
    assert published["effective_to"] is None


def test_month_boundary_day_before(store, good_xlsx):
    v1 = store.import_xlsx(good_xlsx)["version_id"]
    store.publish(v1, "2026-01-01")
    v2 = store.import_xlsx(good_xlsx)["version_id"]
    store.publish(v2, "2026-03-01")
    assert store.get_version(v1)["effective_to"] == "2026-02-28"


def test_year_boundary_day_before(store, good_xlsx):
    v1 = store.import_xlsx(good_xlsx)["version_id"]
    store.publish(v1, "2026-12-01")
    v2 = store.import_xlsx(good_xlsx)["version_id"]
    store.publish(v2, "2027-01-01")
    assert store.get_version(v1)["effective_to"] == "2026-12-31"


def test_draft_versions_do_not_move_effective_to(store, good_xlsx):
    v1 = store.import_xlsx(good_xlsx)["version_id"]
    store.publish(v1, "2026-01-01")
    store.import_xlsx(good_xlsx)  # 只导入不成发布
    assert store.get_version(v1)["effective_to"] is None


def test_three_versions_chain(store, good_xlsx):
    v1 = store.import_xlsx(good_xlsx)["version_id"]
    store.publish(v1, "2026-01-01")
    v2 = store.import_xlsx(good_xlsx)["version_id"]
    store.publish(v2, "2026-02-01")
    v3 = store.import_xlsx(good_xlsx)["version_id"]
    store.publish(v3, "2026-03-15")
    assert store.get_version(v1)["effective_to"] == "2026-01-31"
    assert store.get_version(v2)["effective_to"] == "2026-03-14"
    assert store.get_version(v3)["effective_from"] == "2026-03-15"
