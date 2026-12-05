#!/usr/bin/env python3
"""Fail if install treats same size and mtime as the same audio.

Commit e41adcb: _same_file compared st_size and st_mtime, so a new file with
the same length and the same timestamp second was left uncopied. Compare
bytes with filecmp.cmp(..., shallow=False).
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "generator" / "drova_voice"


def _attrs(node: ast.AST) -> set[str]:
    return {child.attr for child in ast.walk(node) if isinstance(child, ast.Attribute)}


def _imports_cmp(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.module != "filecmp":
            continue
        if any(alias.name == "cmp" for alias in node.names):
            return True
    return False


def _is_filecmp(node: ast.Call, imported_cmp: bool) -> bool:
    func = node.func
    if isinstance(func, ast.Attribute) and func.attr == "cmp":
        return isinstance(func.value, ast.Name) and func.value.id == "filecmp"
    return imported_cmp and isinstance(func, ast.Name) and func.id == "cmp"


def check_source(text: str, label: str) -> list[str]:
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [f"{label}: cannot parse ({exc})"]
    errors: list[str] = []
    imported_cmp = _imports_cmp(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and _is_filecmp(node, imported_cmp):
            shallow = next((keyword for keyword in node.keywords if keyword.arg == "shallow"), None)
            ok = (
                shallow is not None
                and isinstance(shallow.value, ast.Constant)
                and shallow.value.value is False
            )
            if not ok:
                errors.append(
                    f"{label}:{node.lineno}: call filecmp.cmp with shallow=False. "
                    "The default only compares size and mtime, which hid new audio "
                    "(commit e41adcb)."
                )
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            attrs = _attrs(node)
            if "st_size" in attrs and "st_mtime" in attrs:
                errors.append(
                    f"{label}:{node.lineno}: do not treat matching size and mtime as the same "
                    f"file in {node.name}. Compare bytes with filecmp.cmp(..., shallow=False) "
                    "(commit e41adcb)."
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
            print("usage: audio_bytes.py [--file PATH]", file=sys.stderr)
            return 2
        path = Path(argv[1])
        errors = check_source(path.read_text(encoding="utf-8"), str(path))
    elif argv:
        print("usage: audio_bytes.py [--file PATH]", file=sys.stderr)
        return 2
    else:
        errors = check_tree(PACKAGE)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print(f"audio_bytes.py: {len(errors)} problem(s)", file=sys.stderr)
        return 1
    print("audio_bytes.py: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
