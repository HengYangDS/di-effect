"""Fail if disallowed Markdown line-breaks or metadata formatting are used."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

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
BREAK_RE = re.compile(r'<\s*/?\s*br\s*/?\s*>', re.IGNORECASE)
BOLD_LABEL_RE = re.compile(r'^\*\*[^*]+\*\*:\s+\S')
PLAIN_LABEL_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9 /._-]{0,60}:\s+\S')
MIN_BREAK_LEN = 3
SSOT_PARTS_MIN = 2
CANONICAL_THEMATIC_BREAK = '---'
SKIP_ROOTS = {'.git', '.venv', 'venv', 'var', 'node_modules', 'dist', 'build', '.tox'}

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)

app = typer.Typer(
    help='Fail if disallowed Markdown line-breaks or metadata formatting are used.',
    add_completion=False,
)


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
    offenders = []

    candidates = list(_iter_markdown_files(root, _coerce_paths(args.paths)))
    if not candidates:
        emit_line('No markdown files to check.')
        return 0

    for path in candidates:
        rel_path_obj = path.relative_to(root)
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        lines = text.splitlines()
        rel_path = str(rel_path_obj)
        if _is_ssot_path(rel_path_obj):
            offenders.extend(_check_metadata_block(lines, rel_path))
        offenders.extend(_scan_line_rules(lines, rel_path))

    if offenders:
        emit_line('Markdown line-break or metadata issues detected:')
        for item in offenders:
            emit_line(f'- {item}')
        emit_line(
            'Use bullet lists or blank lines; avoid <br>, trailing backslashes, and'
            ' unseparated thematic breaks.'
        )
        return 1

    emit_line('Markdown line-break and metadata check passed.')
    return 0

# ============================================================================
# Helpers
# ============================================================================


def _strip_inline_code(line: str) -> str:
    result = []
    idx = 0
    inline_fence = None
    length = len(line)
    while idx < length:
        if line[idx] == '`':
            fence_len = 1
            while idx + fence_len < length and line[idx + fence_len] == '`':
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
    return ''.join(result)


def _thematic_break_marker(line: str) -> Optional[str]:
    stripped = line.strip()
    if not stripped:
        return None
    condensed = ''.join(ch for ch in stripped if not ch.isspace())
    if len(condensed) < MIN_BREAK_LEN:
        return None
    marker = condensed[0]
    if marker not in {'-', '*', '_'}:
        return None
    if all(ch == marker for ch in condensed):
        return marker
    return None


def _is_thematic_break(line: str) -> bool:
    return _thematic_break_marker(line) is not None


def _is_metadata_candidate(line: str) -> bool:
    stripped = line.lstrip()
    if stripped.startswith(('-', '*', '+')):
        stripped = stripped[1:].lstrip()
    return bool(BOLD_LABEL_RE.match(stripped) or PLAIN_LABEL_RE.match(stripped))


def _find_h1_index(lines: list) -> Optional[int]:
    """Find h1 index."""
    for idx, line in enumerate(lines):
        if line.startswith('# '):
            return idx
    return None


def _metadata_start_index(lines: list, h1_index: int) -> Optional[int]:
    """Return metadata start index."""
    idx = h1_index + 1
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    if idx >= len(lines):
        return None
    return idx


def _metadata_block_terminator(stripped: str) -> bool:
    """Return metadata block terminator."""
    if not stripped:
        return True
    if stripped.startswith(('##', '>')):
        return True
    return _thematic_break_marker(stripped) is not None


def _check_metadata_block(lines: list, rel_path: str) -> list:
    errors = []
    h1_index = _find_h1_index(lines)
    if h1_index is None:
        return errors

    idx = _metadata_start_index(lines, h1_index)
    if idx is None:
        return errors
    if not _is_metadata_candidate(lines[idx]):
        return errors

    while idx < len(lines):
        line = lines[idx]
        stripped = line.lstrip()
        if _metadata_block_terminator(stripped):
            break
        if not _is_metadata_candidate(line):
            break
        if not stripped.startswith('- '):
            errors.append(f"{rel_path}:{idx + 1} metadata entry must use '-' bullet list")
        idx += 1
    return errors


def _is_ssot_path(rel_path_obj: Path) -> bool:
    """Return whether ssot path."""
    return (
        len(rel_path_obj.parts) >= SSOT_PARTS_MIN
        and rel_path_obj.parts[0] == 'docs'
        and rel_path_obj.parts[1] == 'ssot'
    )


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


def _update_frontmatter_state(
    line_no: int,
    stripped: str,
    in_frontmatter: bool,
) -> Tuple[bool, bool]:
    """Return updated frontmatter state and whether to skip the line."""
    if line_no == 1 and stripped == '---':
        return True, True
    if in_frontmatter:
        if stripped == '---':
            return False, True
        return True, True
    return in_frontmatter, False


def _check_inline_breaks(stripped_line: str, rel_path: str, line_no: int) -> list:
    offenders = []
    if BREAK_RE.search(stripped_line):
        offenders.append(f'{rel_path}:{line_no} contains <br> or </br>')
    if stripped_line.rstrip().endswith('\\'):
        offenders.append(f'{rel_path}:{line_no} ends with a backslash')
    return offenders


def _check_thematic_break(
    line: str,
    line_no: int,
    lines: list,
    rel_path: str,
) -> list:
    offenders = []
    if line.strip() != CANONICAL_THEMATIC_BREAK:
        offenders.append(
            f"{rel_path}:{line_no} thematic break must use '{CANONICAL_THEMATIC_BREAK}'"
        )
    if line_no > 1:
        prev_line = lines[line_no - 2]
        if prev_line.strip():
            offenders.append(f'{rel_path}:{line_no} thematic break needs a blank line above')
    return offenders


def _scan_line_rules(lines: list, rel_path: str) -> list:
    """Return scan line rules."""
    offenders = []
    fence = None
    fence_len = 0
    in_frontmatter = False

    for line_no, line in enumerate(lines, 1):
        stripped = line.strip()
        in_frontmatter, skip_line = _update_frontmatter_state(line_no, stripped, in_frontmatter)
        if skip_line:
            continue

        fence, fence_len, is_fence = _update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None:
            continue

        stripped_line = _strip_inline_code(line)
        offenders.extend(_check_inline_breaks(stripped_line, rel_path, line_no))
        marker = _thematic_break_marker(line)
        if marker:
            offenders.extend(_check_thematic_break(line, line_no, lines, rel_path))

    return offenders


def _is_excluded(rel_path: Path) -> bool:
    return rel_path.parts and rel_path.parts[0] in SKIP_ROOTS


def _expand_paths(root: Path, paths: Iterable[Path]) -> Iterable[Path]:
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
                    yield md_path
            continue
        if path.is_file() and path.suffix.lower() == '.md' and not _is_excluded(rel_path):
            if path not in seen:
                seen.add(path)
                yield path


def _iter_markdown_files(root: Path, paths: Optional[Iterable[Path]] = None) -> Iterable[Path]:
    """Return iter markdown files."""
    if paths:
        yield from _expand_paths(root, paths)
        return
    for path in sorted(root.rglob('*.md')):
        if not path.is_file():
            continue
        rel_path_obj = path.relative_to(root)
        if _is_excluded(rel_path_obj):
            continue
        yield path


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
