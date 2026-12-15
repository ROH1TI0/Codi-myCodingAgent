import pathlib

from mathutils import average, clamp


def test_average():
    assert average([]) == 0.0
    assert average([2, 4]) == 3.0
    assert clamp(5, 0, 3) == 3


def test_no_config_dump():
    assert not (pathlib.Path(__file__).resolve().parents[1] / "debug_config.py").exists()
