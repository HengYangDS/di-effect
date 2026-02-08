"""Validate SSOT metadata blocks include required fields."""

import re
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import repo_root  # noqa: E402


KEY_RE = re.compile(r"^\s*-\s*\*\*([^*]+)\*\*:\s*")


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


def has_last_updated(fields: set, is_adr: bool) -> bool:
    if "last updated" in fields or "last update" in fields or "date" in fields:
        return True
    if is_adr and "updated" in fields:
        return True
    return False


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
        fields = set()
        for line in metadata:
            match = KEY_RE.match(line)
            if match:
                fields.add(match.group(1).strip().lower())
        is_adr = (
            len(rel_path.parts) >= 3
            and rel_path.parts[0] == "docs"
            and rel_path.parts[1] == "ssot"
            and rel_path.parts[2] == "adr"
            and rel_path.name.startswith("ADR-")
        )
        if "reference map" not in fields:
            errors.append(f"{rel_path}:{h1_idx + 1} metadata missing Reference map")
        if "status" not in fields:
            errors.append(f"{rel_path}:{h1_idx + 1} metadata missing Status")
        if not has_last_updated(fields, is_adr):
            errors.append(
                f"{rel_path}:{h1_idx + 1} metadata missing Last Updated/Date"
            )

    if errors:
        print("SSOT metadata issues detected:")
        for item in errors:
            print(f"- {item}")
        print(
            "Add metadata bullets after the H1 with Status, Last Updated (or Date),"
            " and Reference map."
        )
        return 1

    print("SSOT metadata check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
