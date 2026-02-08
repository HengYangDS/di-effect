"""Validate common Markdown formatting pitfalls."""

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
ADR_FILE_RE = re.compile(r"^ADR-(\d{3})-")
SERIES_RE = re.compile(r"^\d{2}$")


def first_non_empty(lines: list, start: int = 0) -> tuple:
    for idx in range(start, len(lines)):
        if lines[idx].strip():
            return idx, lines[idx]
    return None, None


def is_front_matter(line: str) -> bool:
    return line.strip() == "---"


def find_front_matter_end(lines: list, start: int) -> int:
    for idx in range(start, len(lines)):
        if lines[idx].strip() == "---":
            return idx
    return -1


def check_heading_prefix(rel_path: Path, title: str) -> list:
    errors = []
    parts = rel_path.parts

    if parts[:2] == ("docs", "ssot"):
        if title and not (title[0].isupper() or title[0].isdigit()):
            errors.append(
                f"{rel_path}: H1 title must start with uppercase letter or digit"
            )

    if rel_path == Path("docs/ssot/README.md") and not title.startswith("DI+Effect"):
        errors.append(f"{rel_path}: H1 title must start with 'DI+Effect'")

    if rel_path == Path("docs/ssot/DOC_REGISTRY.md") and not title.startswith("DOC_REGISTRY"):
        errors.append(f"{rel_path}: H1 title must start with 'DOC_REGISTRY'")

    if rel_path == Path("docs/ssot/NOTICE.md") and not title.startswith("SSOT"):
        errors.append(f"{rel_path}: H1 title must start with 'SSOT'")

    if parts[:3] == ("docs", "ssot", "adr"):
        adr_match = ADR_FILE_RE.match(rel_path.name)
        if adr_match:
            expected = f"ADR-{adr_match.group(1)}"
            if not title.startswith(expected):
                errors.append(
                    f"{rel_path}: H1 title must start with '{expected}'"
                )
        elif rel_path.name == "README.md":
            if not (
                title.startswith("Architecture Decision Records")
                or title.startswith("ADR")
            ):
                errors.append(
                    f"{rel_path}: H1 title must start with 'Architecture Decision Records' or 'ADR'"
                )
        else:
            if not title.startswith("ADR"):
                errors.append(f"{rel_path}: H1 title must start with 'ADR'")

    if parts[:3] == ("docs", "ssot", "core") and len(parts) >= 5:
        series = parts[3]
        if SERIES_RE.match(series) and rel_path.name not in {"README.md", "00_STATUS.md"}:
            if not title.startswith(series):
                errors.append(f"{rel_path}: H1 title must start with '{series}'")

    if rel_path == Path("README.md") and not title.startswith("di-effect"):
        errors.append(f"{rel_path}: H1 title must start with 'di-effect'")

    if len(parts) == 3 and parts[0] == "packages" and parts[2] == "README.md":
        expected = parts[1]
        if not title.startswith(expected):
            errors.append(f"{rel_path}: H1 title must start with '{expected}'")

    return errors


def main() -> int:
    root = repo_root()
    errors = []
    skip_roots = {".git", ".venv", "venv", "var", "node_modules", "dist", "build", ".tox"}

    for path in sorted(root.rglob("*.md")):
        if not path.is_file():
            continue
        rel_path = path.relative_to(root)
        if rel_path.parts and rel_path.parts[0] in skip_roots:
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        lines = text.splitlines()
        first_idx, first_line = first_non_empty(lines)
        if first_line is not None:
            if is_front_matter(first_line):
                end_idx = find_front_matter_end(lines, first_idx + 1)
                if end_idx == -1:
                    errors.append(f"{rel_path}:{first_idx + 1} front matter not closed")
                else:
                    first_idx, first_line = first_non_empty(lines, end_idx + 1)
            if first_line is not None and not first_line.startswith("# "):
                errors.append(
                    f"{rel_path}:{first_idx + 1} missing H1 heading at document start"
                )
            if first_line is not None and first_line.startswith("# "):
                title = first_line[2:].strip()
                errors.extend(check_heading_prefix(rel_path, title))

        fence = None
        fence_len = 0
        for line_no, line in enumerate(lines, 1):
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
                                f"{rel_path}:{line_no} heading missing space after #"
                            )

        if fence is not None:
            errors.append(f"{rel_path}: unclosed code fence")

    if errors:
        print("Markdown format issues detected:")
        for item in errors:
            print(f"- {item}")
        return 1

    print("Markdown format check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
