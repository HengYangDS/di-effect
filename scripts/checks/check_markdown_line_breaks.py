"""Fail if disallowed Markdown line-breaks or metadata formatting are used."""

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
BREAK_RE = re.compile(r"<\s*/?\s*br\s*/?\s*>", re.IGNORECASE)
BOLD_LABEL_RE = re.compile(r"^\*\*[^*]+\*\*:\s+\S")
PLAIN_LABEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 /._-]{0,60}:\s+\S")


def strip_inline_code(line: str) -> str:
    result = []
    idx = 0
    inline_fence = None
    length = len(line)
    while idx < length:
        if line[idx] == "`":
            fence_len = 1
            while idx + fence_len < length and line[idx + fence_len] == "`":
                fence_len += 1
            if inline_fence is None:
                inline_fence = fence_len
            elif fence_len == inline_fence:
                inline_fence = None
            idx += fence_len
            continue
        if inline_fence is None:
            result.append(line[idx])
        idx += 1
    return "".join(result)


def is_thematic_break(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    condensed = "".join(ch for ch in stripped if not ch.isspace())
    if len(condensed) < 3:
        return False
    marker = condensed[0]
    if marker not in {"-", "*", "_"}:
        return False
    return all(ch == marker for ch in condensed)


def is_metadata_candidate(line: str) -> bool:
    stripped = line.lstrip()
    if stripped.startswith(("-", "*", "+")):
        stripped = stripped[1:].lstrip()
    return bool(BOLD_LABEL_RE.match(stripped) or PLAIN_LABEL_RE.match(stripped))


def check_metadata_block(lines: list, rel_path: str) -> list:
    errors = []
    h1_index = None
    for idx, line in enumerate(lines):
        if line.startswith("# "):
            h1_index = idx
            break
    if h1_index is None:
        return errors

    idx = h1_index + 1
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    if idx >= len(lines):
        return errors
    if not is_metadata_candidate(lines[idx]):
        return errors

    while idx < len(lines):
        line = lines[idx]
        stripped = line.lstrip()
        if not stripped:
            break
        if stripped.startswith(("##", "---", ">")):
            break
        if not is_metadata_candidate(line):
            break
        if not stripped.startswith("- "):
            errors.append(
                f"{rel_path}:{idx + 1} metadata entry must use '-' bullet list"
            )
        idx += 1
    return errors


def main() -> int:
    root = repo_root()
    offenders = []
    skip_roots = {".git", ".venv", "venv", "var", "node_modules", "dist", "build", ".tox"}

    for path in sorted(root.rglob("*.md")):
        if not path.is_file():
            continue
        rel_path_obj = path.relative_to(root)
        if rel_path_obj.parts and rel_path_obj.parts[0] in skip_roots:
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        lines = text.splitlines()
        rel_path = str(rel_path_obj)
        if len(rel_path_obj.parts) >= 2 and rel_path_obj.parts[0] == "docs" and rel_path_obj.parts[1] == "ssot":
            offenders.extend(check_metadata_block(lines, rel_path))

        fence = None
        fence_len = 0
        in_frontmatter = False
        for line_no, line in enumerate(lines, 1):
            stripped = line.strip()
            if line_no == 1 and stripped == "---":
                in_frontmatter = True
                continue
            if in_frontmatter:
                if stripped == "---":
                    in_frontmatter = False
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
                continue
            if fence is not None:
                continue

            stripped_line = strip_inline_code(line)
            if BREAK_RE.search(stripped_line):
                offenders.append(f"{rel_path}:{line_no} contains <br> or </br>")
            if stripped_line.rstrip().endswith("\\"):
                offenders.append(f"{rel_path}:{line_no} ends with a backslash")
            if is_thematic_break(line) and line_no > 1:
                prev_line = lines[line_no - 2]
                if prev_line.strip():
                    offenders.append(
                        f"{rel_path}:{line_no} thematic break needs a blank line above"
                    )

    if offenders:
        print("Markdown line-break or metadata issues detected:")
        for item in offenders:
            print(f"- {item}")
        print(
            "Use bullet lists or blank lines; avoid <br>, trailing backslashes, and"
            " unseparated thematic breaks."
        )
        return 1

    print("Markdown line-break and metadata check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
