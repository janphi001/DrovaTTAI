import math

import pytest

from drova_voice.numbers import json_float, whole_number


def test_bool_is_not_a_whole_number():
    with pytest.raises(ValueError, match="Wahrheitswert"):
        whole_number(True)
    with pytest.raises(ValueError, match="Wahrheitswert"):
        whole_number(False)


def test_whole_number_keeps_ints_and_digit_text():
    assert whole_number(12) == 12
    assert whole_number("-3") == -3
    with pytest.raises(ValueError):
        whole_number(1.5)
    with pytest.raises(ValueError):
        whole_number("1.5")


def test_bool_is_not_a_json_float():
    with pytest.raises(ValueError, match="Wahrheitswert"):
        json_float(True)


def test_json_float_keeps_finite_numbers():
    assert json_float(2) == 2.0
    assert json_float("1.5") == 1.5
    with pytest.raises(ValueError):
        json_float(math.nan)
    with pytest.raises(ValueError):
        json_float(None)
