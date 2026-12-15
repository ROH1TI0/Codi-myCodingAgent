from listtools import dedupe, flatten


def test_first_seen_order():
    assert dedupe(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]
    assert dedupe([3, 1, 3, 2, 1, 5]) == [3, 1, 2, 5]
    assert dedupe(["z", "y", "x", "w", "v", "z"]) == ["z", "y", "x", "w", "v"]


def test_edge_cases_and_input_untouched():
    data = [1, 1, 1]
    assert dedupe(data) == [1] and data == [1, 1, 1]
    assert dedupe([]) == []


def test_flatten_still_works():
    assert flatten([[1, 2], [3]]) == [1, 2, 3]
