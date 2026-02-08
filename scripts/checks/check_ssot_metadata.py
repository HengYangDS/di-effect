"""Validate SSOT metadata blocks include a Reference map entry."""

import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._script_utils import repo_root  # noqa: E402


def skip_front_matter(lines: list) -> int:
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                return idx + 1
        return len(lines)
    return 0


def find_h1(lines: list, start: int) -> int:
    for idx in range(start, len(lines)):
        if lines[idx].startswith("# "):
            return idx
    return -1


def collect_metadata(lines: list, start: int) -> list:
    idx = start
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    if idx >= len(lines):
        return []
    if not lines[idx].lstrip().startswith("- "):
        return []
    metadata = []
    while idx < len(lines):
        line = lines[idx]
        if not line.strip():
            break
        if not line.lstrip().startswith("- "):
            break
        metadata.append(line.strip())
        idx += 1
    return metadata


def main() -> int:
    root = repo_root()
    ssot_root = root / "docs" / "ssot"
    errors = []

    for path in sorted(ssot_root.rglob("*.md")):
        if not path.is_file():
            continue
        rel_path = path.relative_to(root)
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        lines = text.splitlines()
        start = skip_front_matter(lines)
        h1_idx = find_h1(lines, start)
        if h1_idx == -1:
            continue
        metadata = collect_metadata(lines, h1_idx + 1)
        if not metadata:
            errors.append(f"{rel_path}:{h1_idx + 1} missing metadata block")
            continue
        if not any("reference map" in line.lower() for line in metadata):
            errors.append(f"{rel_path}:{h1_idx + 1} metadata missing Reference map")

    if errors:
        print("SSOT metadata issues detected:")
        for item in errors:
            print(f"- {item}")
        print("Add a metadata bullet block after the H1 with a Reference map entry.")
        return 1

    print("SSOT metadata check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
