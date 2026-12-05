#!/usr/bin/env python3
"""Fail if the engine client decodes worker stdout as text.

Commit cc828d1: a text pipe with errors="replace" turned a UTF-8 character
split across reads into U+FFFD, and that byte then parsed as JSON. One
pipe.write can also send only part of a request when bufsize is 0.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLIENT = ROOT / "generator" / "drova_voice" / "engines" / "client.py"
_TEXT_MODE = {"text", "encoding", "errors", "universal_newlines"}


def _is_popen(node: ast.Call) -> bool:
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr == "Popen"
    return isinstance(func, ast.Name) and func.id == "Popen"


def check_source(text: str, label: str) -> list[str]:
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [f"{label}: cannot parse ({exc})"]
    errors: list[str] = []
    popens = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and _is_popen(node)]
    if not popens:
        errors.append(
            f"{label}: open the worker with subprocess.Popen in binary mode (bufsize 0)."
        )
    for node in popens:
        for keyword in node.keywords:
            if keyword.arg in _TEXT_MODE:
                errors.append(
                    f"{label}:{node.lineno}: do not open the worker pipe in text mode "
                    f"({keyword.arg}=). Decode a full stdout line as strict UTF-8. "
                    "errors='replace' turns a split multibyte character into U+FFFD "
                    "inside JSON (commit cc828d1)."
                )
        bufsize = next((keyword for keyword in node.keywords if keyword.arg == "bufsize"), None)
        if (
            bufsize is None
            or not isinstance(bufsize.value, ast.Constant)
            or bufsize.value.value != 0
        ):
            errors.append(
                f"{label}:{node.lineno}: set subprocess.Popen bufsize to 0. "
                "A buffered text pipe both splits UTF-8 and hides short writes."
            )
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr == "decode" and any(keyword.arg == "errors" for keyword in node.keywords):
            errors.append(
                f"{label}:{node.lineno}: decode worker stdout with strict UTF-8. "
                "Do not pass errors= to bytes.decode (commit cc828d1)."
            )
    looped = False
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef) or node.name != "_write_all":
            continue
        has_while = any(isinstance(child, ast.While) for child in ast.walk(node))
        has_write = any(
            isinstance(child, ast.Call)
            and isinstance(child.func, ast.Attribute)
            and child.func.attr == "write"
            for child in ast.walk(node)
        )
        looped = has_while and has_write
    if not looped:
        errors.append(
            f"{label}: write worker stdin in a loop inside _write_all. "
            "One pipe.write can send only part of the request (commit cc828d1)."
        )
    return errors


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--file":
        if len(argv) != 2:
            print("usage: worker_stdout.py [--file PATH]", file=sys.stderr)
            return 2
        path = Path(argv[1])
        errors = check_source(path.read_text(encoding="utf-8"), str(path))
    elif argv:
        print("usage: worker_stdout.py [--file PATH]", file=sys.stderr)
        return 2
    else:
        errors = check_source(CLIENT.read_text(encoding="utf-8"), CLIENT.relative_to(ROOT).as_posix())
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print(f"worker_stdout.py: {len(errors)} problem(s)", file=sys.stderr)
        return 1
    print("worker_stdout.py: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
