from search import find_index


def test_every_position_is_found():
    items = [1, 3, 5, 7, 9, 11]
    for index, value in enumerate(items):
        assert find_index(items, value) == index
    assert find_index([4], 4) == 0


def test_missing_values():
    assert find_index([1, 3, 5, 7], 4) == -1
    assert find_index([1, 3, 5, 7], 0) == -1
    assert find_index([1, 3, 5, 7], 8) == -1
    assert find_index([], 1) == -1
