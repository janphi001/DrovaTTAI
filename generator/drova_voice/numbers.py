from __future__ import annotations

import math


def whole_number(value: object) -> int:
    if isinstance(value, bool):
        raise ValueError(f"ganze Zahl erwartet, kein Wahrheitswert: {value!r}")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            pass
    raise ValueError(f"ganze Zahl erwartet: {value!r}")


def json_float(value: object) -> float:
    if isinstance(value, bool):
        raise ValueError(f"Zahl erwartet, kein Wahrheitswert: {value!r}")
    if not isinstance(value, (int, float, str)):
        raise ValueError(f"Zahl erwartet: {value!r}")
    try:
        number = float(value)
    except ValueError:
        raise ValueError(f"Zahl erwartet: {value!r}") from None
    if not math.isfinite(number):
        raise ValueError(f"Zahl erwartet: {value!r}")
    return number
