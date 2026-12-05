#!/usr/bin/env python3
"""Fail if int() or float() is called on a JSON field.

bool is a subclass of int, so int(True) is 1 and float(True) is 1.0.
Commit 9fbfe3a: _expected_id used int(row["choiceIndex"]), and True became
1 before choice_id could reject the bool. Use drova_voice.numbers.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "generator" / "drova_voice"


def _json_field(node: ast.expr) -> bool:
    if isinstance(node, ast.Subscript):
        return True
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "get"
    )


def check_source(text: str, label: str) -> list[str]:
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [f"{label}: cannot parse ({exc})"]
    errors: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            continue
        if node.func.id not in {"int", "float"} or len(node.args) != 1 or node.keywords:
            continue
        if not _json_field(node.args[0]):
            continue
        errors.append(
            f"{label}:{node.lineno}: do not call {node.func.id}() on a JSON field. "
            "bool is a subclass of int, so int(True) is 1 and float(True) is 1.0 "
            "(commit 9fbfe3a). Use whole_number or json_float from drova_voice.numbers."
        )
    return errors


def check_tree(root: Path) -> list[str]:
    errors: list[str] = []
    for path in sorted(root.rglob("*.py")):
        label = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)
        errors.extend(check_source(path.read_text(encoding="utf-8"), label))
    return errors


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--file":
        if len(argv) != 2:
            print("usage: json_numbers.py [--file PATH]", file=sys.stderr)
            return 2
        path = Path(argv[1])
        errors = check_source(path.read_text(encoding="utf-8"), str(path))
    elif argv:
        print("usage: json_numbers.py [--file PATH]", file=sys.stderr)
        return 2
    else:
        errors = check_tree(PACKAGE)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print(f"json_numbers.py: {len(errors)} problem(s)", file=sys.stderr)
        return 1
    print("json_numbers.py: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
