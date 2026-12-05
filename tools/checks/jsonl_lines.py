#!/usr/bin/env python3
"""Fail if generator code splits JSON or JSONL with str.splitlines().

Commit 966073a stopped read_jsonl from using splitlines(): it also splits on
U+2028, U+2029 and U+0085, and json.dumps(ensure_ascii=False) writes those
inside a row. Commit 85d8f02 added read_runtime_lines with splitlines() again.
Loc files are line-oriented; loc.py may keep splitlines().
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "generator" / "drova_voice"
ALLOWED = {PACKAGE / "loc.py"}


def check_source(text: str, label: str) -> list[str]:
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [f"{label}: cannot parse ({exc})"]
    errors: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute) or func.attr != "splitlines":
            continue
        errors.append(
            f"{label}:{node.lineno}: split JSON and JSONL on '\\n' only. "
            "str.splitlines() also splits on U+2028, U+2029 and U+0085, which "
            "json.dumps(ensure_ascii=False) writes inside a row. "
            "Use drova_voice.jsonl readers, or str.split('\\n'). loc.py is the loc-file exception."
        )
    return errors


def check_tree(root: Path) -> list[str]:
    errors: list[str] = []
    for path in sorted(root.rglob("*.py")):
        if path in ALLOWED:
            continue
        label = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)
        errors.extend(check_source(path.read_text(encoding="utf-8"), label))
    return errors


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--file":
        if len(argv) != 2:
            print("usage: jsonl_lines.py [--file PATH]", file=sys.stderr)
            return 2
        path = Path(argv[1])
        errors = check_source(path.read_text(encoding="utf-8"), str(path))
    elif argv:
        print("usage: jsonl_lines.py [--file PATH]", file=sys.stderr)
        return 2
    else:
        errors = check_tree(PACKAGE)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print(f"jsonl_lines.py: {len(errors)} problem(s)", file=sys.stderr)
        return 1
    print("jsonl_lines.py: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
