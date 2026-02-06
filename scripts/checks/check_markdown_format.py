"""Validate common Markdown formatting pitfalls."""

import re
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._script_utils import repo_root  # noqa: E402


FENCE_RE = re.compile(r"^\s*([`~]{3,})(.*)$")


def main() -> int:
    root = repo_root()
    errors = []

    for path in sorted(root.rglob("*.md")):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        fence = None
        fence_len = 0
        for line_no, line in enumerate(text.splitlines(), 1):
            fence_match = FENCE_RE.match(line)
            if fence_match:
                fence_chars = fence_match.group(1)
                if fence is None:
                    fence = fence_chars[0]
                    fence_len = len(fence_chars)
                elif fence_chars[0] == fence and len(fence_chars) >= fence_len:
                    fence = None
                    fence_len = 0
                continue

            if fence is None:
                stripped = line.lstrip()
                if stripped.startswith("#"):
                    count = 0
                    for ch in stripped:
                        if ch == "#":
                            count += 1
                        else:
                            break
                    if 1 <= count <= 6:
                        tail = stripped[count:]
                        if tail and not tail.startswith(" "):
                            errors.append(
                                f"{path.relative_to(root)}:{line_no} heading missing space after #"
                            )

        if fence is not None:
            errors.append(f"{path.relative_to(root)}: unclosed code fence")

    if errors:
        print("Markdown format issues detected:")
        for item in errors:
            print(f"- {item}")
        return 1

    print("Markdown format check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
