#!/usr/bin/env python3
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_GROUPS = (
    ("README.md", "README.ru.md", "README.zh-CN.md"),
    ("INSTALL.md", "INSTALL.ru.md", "INSTALL.zh-CN.md"),
    ("docs/studio.md", "docs/studio.ru.md", "docs/studio.zh-CN.md"),
    ("docs/usage.md", "docs/usage.ru.md", "docs/usage.zh-CN.md"),
    (
        "docs/macos-studio.md",
        "docs/macos-studio.ru.md",
        "docs/macos-studio.zh-CN.md",
    ),
)
LINK_PATTERN = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
LANGUAGE_MARKERS = ("English", "Русский", "简体中文")


def fail(message: str) -> None:
    print(f"documentation check: {message}", file=sys.stderr)
    raise SystemExit(1)


def check_file(relative: str) -> None:
    path = ROOT / relative
    if not path.is_file():
        fail(f"missing required file: {relative}")
    text = path.read_text(encoding="utf-8")
    for marker in LANGUAGE_MARKERS:
        if marker not in text[:500]:
            fail(f"{relative} has no language marker: {marker}")

    for raw_target in LINK_PATTERN.findall(text):
        target = raw_target.split("#", 1)[0].strip()
        if not target or target.startswith(("http://", "https://", "mailto:")):
            continue
        resolved = (path.parent / target).resolve()
        try:
            resolved.relative_to(ROOT.resolve())
        except ValueError:
            fail(f"{relative} links outside the repository: {raw_target}")
        if not resolved.exists():
            fail(f"{relative} has a broken link: {raw_target}")


def main() -> None:
    for group in REQUIRED_GROUPS:
        for relative in group:
            check_file(relative)
    check_file("docs/README.md")
    print("localized documentation: OK")


if __name__ == "__main__":
    main()
