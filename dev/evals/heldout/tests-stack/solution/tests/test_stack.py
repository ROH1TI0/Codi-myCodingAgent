import pytest
from stack import Stack


def test_last_in_first_out():
    s = Stack()
    s.push(1)
    s.push(2)
    s.push(3)
    assert s.pop() == 3 and s.pop() == 2 and len(s) == 1


def test_peek_does_not_remove():
    s = Stack()
    s.push("a")
    s.push("b")
    assert s.peek() == "b" and len(s) == 2 and s.pop() == "b"


def test_empty_stack_errors():
    s = Stack()
    with pytest.raises(IndexError):
        s.pop()
    with pytest.raises(IndexError):
        s.peek()
