"""Fail if invalid HTML break tags are used in Markdown."""

from pathlib import Path
import re

from _script_utils import repo_root  # noqa: E402


BAD_BREAK_RE = re.compile(r"</br>", re.IGNORECASE)


def main() -> int:
    root = repo_root()
    offenders = []

    for path in sorted(root.rglob("*.md")):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for line_no, line in enumerate(text.splitlines(), 1):
            if BAD_BREAK_RE.search(line):
                offenders.append(f"{path.relative_to(root)}:{line_no} contains </br>")

    if offenders:
        print("Invalid Markdown line breaks detected:")
        for item in offenders:
            print(f"- {item}")
        print("Use <br> instead of </br>.")
        return 1

    print("Markdown line break check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
