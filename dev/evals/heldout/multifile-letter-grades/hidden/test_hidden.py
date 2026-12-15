from school.report import report
from school.scale import letter


def test_cutoffs_are_inclusive():
    assert [letter(s) for s in (100, 90, 89.5, 80, 79, 70, 60, 59.9, 0)] == [
        "A", "A", "B", "B", "C", "C", "D", "F", "F"]


def test_report_uses_inclusive_cutoffs():
    assert report({"Ben": 80, "Ana": 90, "Cy": 59}) == ["Ana: 90 (A)", "Ben: 80 (B)", "Cy: 59 (F)"]
