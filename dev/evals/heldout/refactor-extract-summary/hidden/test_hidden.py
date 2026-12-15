import ast
import pathlib

import sales
from sales import report, summarize

ROWS = [("west", 10.0), ("east", 5.5), ("west", 4.5)]


def test_summarize():
    assert summarize(ROWS) == {"count": 3, "total": 20.0, "average": 20.0 / 3}
    assert summarize([]) == {"count": 0, "total": 0.0, "average": 0.0}


def test_report_unchanged():
    assert report(ROWS) == "Sales: 3\nTotal: 20.00\nAverage: 6.67\nRegions: east, west"
    assert report([]) == "Sales: 0\nTotal: 0.00\nAverage: 0.00"


def test_report_calls_summarize():
    tree = ast.parse(pathlib.Path(sales.__file__).read_text())
    report_def = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "report")
    calls = {n.func.id for n in ast.walk(report_def) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert "summarize" in calls
