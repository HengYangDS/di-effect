"""Validate Markdown structure rules (headings, tables)."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import normalize_path
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
TABLE_SEP_RE = re.compile(r'^\s*\|?\s*:?[-]+:?\s*(\|\s*:?[-]+:?\s*)+\|?\s*$')
SETEXT_RE = re.compile(r'^\s*=+\s*$')
MAX_HEADING_LEVEL = 6
THEMATIC_BREAK_MARKERS = {'-'}
MIN_BREAK_LEN = 3
SKIP_ROOTS = {'.git', '.venv', 'venv', 'var', 'node_modules', 'dist', 'build', '.tox'}

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)

app = typer.Typer(help='Validate Markdown structure rules (headings, tables).', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    issues = []

    candidates = _iter_markdown_files(root, _coerce_paths(args.paths))
    if not candidates:
        emit_line('No markdown files to check.')
        return 0

    for path in candidates:
        rel_path = path.relative_to(root)
        issues.extend(_check_file(path, str(rel_path)))

    if issues:
        emit_line('Markdown structure issues detected:')
        for item in issues:
            emit_line(f'- {item}')
        emit_line('Keep heading hierarchy (no jumps) and consistent table column counts.')
        return 1

    emit_line('Markdown structure check passed.')
    return 0

# ============================================================================
# Helpers
# ============================================================================


def _split_table_cells(line: str) -> list:
    stripped = line.strip()
    if stripped.startswith('|'):
        stripped = stripped[1:]
    if stripped.endswith('|'):
        stripped = stripped[:-1]
    cells = []
    current = []
    escape = False
    for ch in stripped:
        if escape:
            current.append(ch)
            escape = False
        elif ch == '\\':
            escape = True
        elif ch == '|':
            cells.append(''.join(current).strip())
            current = []
        else:
            current.append(ch)
    if escape:
        current.append('\\')
    cells.append(''.join(current).strip())
    return cells


def _update_fence_state(
    line: str,
    fence: Optional[str],
    fence_len: int,
) -> tuple:
    """Build update fence state."""
    fence_match = FENCE_RE.match(line)
    if not fence_match:
        return fence, fence_len, False
    fence_chars = fence_match.group(1)
    if fence is None:
        return fence_chars[0], len(fence_chars), True
    if fence_chars[0] == fence and len(fence_chars) >= fence_len:
        return None, 0, True
    return fence, fence_len, True


def _content_flags(lines: list) -> List[bool]:
    """Return content flags."""
    flags = [False] * len(lines)
    in_frontmatter = bool(lines) and lines[0].strip() == '---'
    fence = None
    fence_len = 0
    for idx, line in enumerate(lines):
        line_no = idx + 1
        if in_frontmatter:
            if line_no != 1 and line.strip() == '---':
                in_frontmatter = False
            continue
        fence, fence_len, is_fence = _update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None:
            continue
        flags[idx] = True
    return flags


def _next_non_empty(lines: list, flags: List[bool], start: int) -> Optional[int]:
    """Return next non empty."""
    for idx in range(start, len(lines)):
        if flags[idx] and lines[idx].strip():
            return idx
    return None


def _prev_non_empty(lines: list, flags: List[bool], start: int) -> Optional[int]:
    """Return prev non empty."""
    for idx in range(start, -1, -1):
        if flags[idx] and lines[idx].strip():
            return idx
    return None


def _heading_level(stripped: str) -> Optional[int]:
    """Return heading level."""
    if not stripped.startswith('#'):
        return None
    count = 0
    for ch in stripped:
        if ch == '#':
            count += 1
        else:
            break
    if 1 <= count <= MAX_HEADING_LEVEL and stripped[count : count + 1] == ' ':
        return count
    return None


def _is_thematic_break(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    condensed = ''.join(ch for ch in stripped if not ch.isspace())
    if len(condensed) < MIN_BREAK_LEN:
        return False
    marker = condensed[0]
    if marker not in THEMATIC_BREAK_MARKERS:
        return False
    return all(ch == marker for ch in condensed)


def _check_thematic_breaks(lines: list, flags: List[bool], rel_path: str) -> list:
    """Return check thematic breaks."""
    errors = []
    seen_first_h2 = False

    idx = 0
    while idx < len(lines):
        if not flags[idx]:
            idx += 1
            continue

        line = lines[idx]
        line_no = idx + 1

        if _is_thematic_break(line):
            next_idx = _next_non_empty(lines, flags, idx + 1)
            if next_idx is None or not lines[next_idx].startswith('## '):
                errors.append(f'{rel_path}:{line_no} thematic break must precede an H2 heading')
            idx += 1
            continue

        stripped = line.lstrip()
        if stripped.startswith('## '):
            if seen_first_h2:
                prev_idx = _prev_non_empty(lines, flags, idx - 1)
                if prev_idx is None or not _is_thematic_break(lines[prev_idx]):
                    errors.append(f'{rel_path}:{line_no} missing thematic break before H2 heading')
            seen_first_h2 = True

        idx += 1

    return errors


def _check_heading_hierarchy(lines: list, flags: List[bool], rel_path: str) -> list:
    """Return check heading hierarchy."""
    errors = []
    last_heading = None
    for idx, line in enumerate(lines):
        if not flags[idx]:
            continue
        heading = _heading_level(line.lstrip())
        if heading is None:
            continue
        if last_heading is not None and heading > last_heading + 1:
            errors.append(f'{rel_path}:{idx + 1} heading jump {last_heading} -> {heading}')
        last_heading = heading
    return errors


def _check_setext_headings(lines: list, flags: List[bool], rel_path: str) -> list:
    """Return check setext headings."""
    errors = []
    for idx, line in enumerate(lines):
        if not flags[idx]:
            continue
        if not SETEXT_RE.match(line):
            continue
        prev_idx = _prev_non_empty(lines, flags, idx - 1)
        prev_line = lines[prev_idx] if prev_idx is not None else ''
        if prev_line.strip():
            errors.append(f'{rel_path}:{idx + 1} setext headings are not allowed')
    return errors


def _check_tables(lines: list, flags: List[bool], rel_path: str) -> list:
    """Return check tables."""
    errors = []
    idx = 0
    while idx < len(lines):
        if not flags[idx]:
            idx += 1
            continue
        line = lines[idx]
        if (
            '|' in line
            and idx + 1 < len(lines)
            and flags[idx + 1]
            and TABLE_SEP_RE.match(lines[idx + 1])
        ):
            header_cells = _split_table_cells(line)
            col_count = len(header_cells)
            row_idx = idx + 2
            while row_idx < len(lines):
                if not flags[row_idx]:
                    break
                row_line = lines[row_idx]
                if not row_line.strip():
                    break
                if TABLE_SEP_RE.match(row_line):
                    break
                if '|' not in row_line:
                    break
                row_cells = _split_table_cells(row_line)
                if len(row_cells) != col_count:
                    errors.append(
                        f'{rel_path}:{row_idx + 1} table columns {len(row_cells)} != {col_count}'
                    )
                row_idx += 1
            idx = row_idx
            continue
        idx += 1
    return errors


def _check_file(path: Path, rel_path: str) -> list:
    text = read_text(path, encoding='utf-8-sig', errors='replace')
    lines = text.splitlines()
    errors = []
    flags = _content_flags(lines)

    errors.extend(_check_thematic_breaks(lines, flags, rel_path))
    errors.extend(_check_heading_hierarchy(lines, flags, rel_path))
    errors.extend(_check_setext_headings(lines, flags, rel_path))
    errors.extend(_check_tables(lines, flags, rel_path))

    return errors


def _is_excluded(rel_path: Path) -> bool:
    return rel_path.parts and rel_path.parts[0] in SKIP_ROOTS


def _expand_paths(root: Path, paths: List[Path]) -> List[Path]:
    expanded: List[Path] = []
    seen = set()
    for raw in paths:
        path = normalize_path(raw, root)
        try:
            rel_path = path.relative_to(root)
        except ValueError:
            continue
        if path.is_dir():
            for md_path in sorted(path.rglob('*.md')):
                if not md_path.is_file():
                    continue
                try:
                    rel_md = md_path.relative_to(root)
                except ValueError:
                    continue
                if _is_excluded(rel_md):
                    continue
                if md_path not in seen:
                    seen.add(md_path)
                    expanded.append(md_path)
            continue
        if path.is_file() and path.suffix.lower() == '.md' and not _is_excluded(rel_path):
            if path not in seen:
                seen.add(path)
                expanded.append(path)
    return expanded


def _iter_markdown_files(root: Path, paths: Optional[List[Path]] = None) -> List[Path]:
    if paths:
        return _expand_paths(root, paths)
    candidates: List[Path] = []
    for path in sorted(root.rglob('*.md')):
        if not path.is_file():
            continue
        rel_path = path.relative_to(root)
        if _is_excluded(rel_path):
            continue
        candidates.append(path)
    return candidates


def _coerce_paths(raw) -> List[Path]:
    if raw is None:
        return []
    if isinstance(raw, (str, Path)):
        return [Path(raw)]
    return [Path(item) for item in raw]


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
