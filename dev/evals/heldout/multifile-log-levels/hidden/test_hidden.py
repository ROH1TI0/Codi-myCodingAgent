from logkit.filters import filter_records
from logkit.levels import severity

RECORDS = [
    {"level": "debug", "message": "a"},
    {"level": "INFO", "message": "b"},
    {"level": "WARNING", "message": "c"},
    {"level": "error", "message": "d"},
]


def messages(minimum):
    return [r["message"] for r in filter_records(RECORDS, minimum)]


def test_levels_filter_in_order():
    assert messages("DEBUG") == ["a", "b", "c", "d"]
    assert messages("INFO") == ["b", "c", "d"]
    assert messages("warning") == ["c", "d"]
    assert messages("ERROR") == ["d"]


def test_severity_is_strictly_increasing():
    order = [severity(name) for name in ("DEBUG", "INFO", "WARNING", "ERROR")]
    assert order == sorted(order) and len(set(order)) == 4
