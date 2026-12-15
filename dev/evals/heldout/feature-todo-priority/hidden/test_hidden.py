import pytest
from todo import TodoList


def make():
    todo = TodoList()
    todo.add("email")
    todo.add("taxes", "high")
    todo.add("plants", "low")
    todo.add("rent", priority="high")
    todo.add("gym", "normal")
    return todo


def test_by_priority_is_grouped_and_stable():
    assert make().by_priority() == ["taxes", "rent", "email", "gym", "plants"]


def test_completed_items_are_left_out():
    todo = make()
    todo.complete("taxes")
    assert todo.by_priority() == ["rent", "email", "gym", "plants"]
    assert todo.open_titles() == ["email", "plants", "rent", "gym"]


def test_invalid_priority_and_title():
    todo = TodoList()
    with pytest.raises(ValueError):
        todo.add("x", "urgent")
    with pytest.raises(ValueError):
        todo.add("  ")
    assert todo.by_priority() == []
