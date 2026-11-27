"""AC4：修改已发布版本的请求返回 409。"""

import pytest

from quote_rules import ConflictError
from tests.conftest import GOOD_ROWS, HEADER


def test_update_published_returns_409(imported):
    store, version_id = imported
    store.publish(version_id, "2026-01-01")
    changed = [list(r) for r in GOOD_ROWS]
    changed[0][2] = 1300.0
    with pytest.raises(ConflictError) as excinfo:
        store.update_version(version_id, HEADER, changed)
    assert excinfo.value.status_code == 409


def test_update_published_does_not_change_rows(imported):
    store, version_id = imported
    store.publish(version_id, "2026-01-01")
    changed = [list(r) for r in GOOD_ROWS]
    changed[0][2] = 1300.0
    with pytest.raises(ConflictError):
        store.update_version(version_id, HEADER, changed)
    assert float(store.get_version(version_id)["rows"][0]["单价"]) == 1200.0


def test_update_draft_is_allowed(imported):
    store, version_id = imported
    changed = [list(r) for r in GOOD_ROWS]
    changed[0][2] = 1300.0
    updated = store.update_version(version_id, HEADER, changed)
    assert updated["status"] == "draft"
    assert float(updated["rows"][0]["单价"]) == 1300.0


def test_republish_published_returns_409(imported):
    store, version_id = imported
    store.publish(version_id, "2026-01-01")
    with pytest.raises(ConflictError) as excinfo:
        store.publish(version_id, "2026-02-01")
    assert excinfo.value.status_code == 409


def test_update_published_twice_still_409(imported):
    store, version_id = imported
    store.publish(version_id, "2026-01-01")
    for _ in range(2):
        with pytest.raises(ConflictError) as excinfo:
            store.update_version(version_id, HEADER, GOOD_ROWS)
        assert excinfo.value.status_code == 409
