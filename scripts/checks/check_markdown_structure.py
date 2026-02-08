"""Validate Markdown structure rules (headings, tables)."""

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


FENCE_RE = re.compile(r"^\s*([`~]{3,})(.*)$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?[-]+:?\s*(\|\s*:?[-]+:?\s*)+\|?\s*$")
SETEXT_RE = re.compile(r"^\s*=+\s*$")


def split_table_cells(line: str) -> list:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    cells = []
    current = []
    escape = False
    for ch in stripped:
        if escape:
            current.append(ch)
            escape = False
        elif ch == "\\":
            escape = True
        elif ch == "|":
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
    if escape:
        current.append("\\")
    cells.append("".join(current).strip())
    return cells


def check_file(path: Path, rel_path: str) -> list:
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    lines = text.splitlines()
    errors = []

    in_frontmatter = bool(lines) and lines[0].strip() == "---"
    fence = None
    fence_len = 0
    last_heading = None

    idx = 0
    while idx < len(lines):
        line = lines[idx]
        line_no = idx + 1

        if in_frontmatter:
            if line_no != 1 and line.strip() == "---":
                in_frontmatter = False
            idx += 1
            continue

        fence_match = FENCE_RE.match(line)
        if fence_match:
            fence_chars = fence_match.group(1)
            if fence is None:
                fence = fence_chars[0]
                fence_len = len(fence_chars)
            elif fence_chars[0] == fence and len(fence_chars) >= fence_len:
                fence = None
                fence_len = 0
            idx += 1
            continue

        if fence is not None:
            idx += 1
            continue

        stripped = line.lstrip()
        if stripped.startswith("#"):
            count = 0
            for ch in stripped:
                if ch == "#":
                    count += 1
                else:
                    break
            if 1 <= count <= 6 and stripped[count:count + 1] == " ":
                if last_heading is not None and count > last_heading + 1:
                    errors.append(
                        f"{rel_path}:{line_no} heading jump {last_heading} -> {count}"
                    )
                last_heading = count
            idx += 1
            continue

        if SETEXT_RE.match(line):
            prev = lines[idx - 1] if idx >= 1 else ""
            if prev.strip():
                errors.append(f"{rel_path}:{line_no} setext headings are not allowed")
            idx += 1
            continue

        if "|" in line and idx + 1 < len(lines) and TABLE_SEP_RE.match(lines[idx + 1]):
            header_cells = split_table_cells(line)
            col_count = len(header_cells)
            row_idx = idx + 2
            while row_idx < len(lines):
                row_line = lines[row_idx]
                if not row_line.strip():
                    break
                if FENCE_RE.match(row_line):
                    break
                if TABLE_SEP_RE.match(row_line):
                    break
                if "|" not in row_line:
                    break
                row_cells = split_table_cells(row_line)
                if len(row_cells) != col_count:
                    errors.append(
                        f"{rel_path}:{row_idx + 1} table columns {len(row_cells)} != {col_count}"
                    )
                row_idx += 1
            idx = row_idx
            continue

        idx += 1

    return errors


def main() -> int:
    root = repo_root()
    skip_roots = {".git", ".venv", "venv", "var", "node_modules", "dist", "build", ".tox"}
    issues = []

    for path in sorted(root.rglob("*.md")):
        if not path.is_file():
            continue
        rel_path = path.relative_to(root)
        if rel_path.parts and rel_path.parts[0] in skip_roots:
            continue
        issues.extend(check_file(path, str(rel_path)))

    if issues:
        print("Markdown structure issues detected:")
        for item in issues:
            print(f"- {item}")
        print("Keep heading hierarchy (no jumps) and consistent table column counts.")
        return 1

    print("Markdown structure check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
