"""Fix common documentation formatting issues.

Automatically repairs:
- List indentation (normalize to 2 spaces)
- Trailing whitespace
- Multiple blank lines
- Line endings (LF only)
- Table header/separator formatting (opt-in)

Usage:
    python scripts/maintenance/fix_doc_format.py [--check] [--file FILE] [--include-archive]
    python scripts/maintenance/fix_doc_format.py --fix-tables
    python scripts/maintenance/fix_doc_format.py docs rules --fix-tables
"""

# ============================================================================
# Imports
# ============================================================================

import pathlib
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
REPO_ROOT = repo_root()
DOCS_ROOT = REPO_ROOT / 'docs' / 'ssot'


FIX_TYPES = (
    'list_indentation',
    'trailing_whitespace',
    'multiple_blank_lines',
    'line_endings',
    'table_separators',
)

FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
TABLE_SEP_RE = re.compile(r'^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$')

# ============================================================================
# CLI
# ============================================================================

CHECK_OPTION = typer.Option(False, '--check', help='Check only, do not modify files.')

FILE_OPTION = typer.Option(None, '--file', help='Fix specific file instead of all SSOT docs.')

INCLUDE_ARCHIVE_OPTION = typer.Option(
    False, '--include-archive', help='Include docs/ssot/.archive in the scan.'
)

FIX_TABLES_OPTION = typer.Option(
    False,
    '--fix-tables',
    help='Normalize table headers and separators (opt-in).',
)

VERBOSE_OPTION = typer.Option(False, '--verbose', '-v', help='Verbose output.')

app = typer.Typer(help='Fix common documentation formatting issues.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan (defaults to docs/ssot).',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[pathlib.Path] = PATHS_ARGUMENT,
    check: bool = CHECK_OPTION,
    file: Optional[pathlib.Path] = FILE_OPTION,
    include_archive: bool = INCLUDE_ARCHIVE_OPTION,
    fix_tables: bool = FIX_TABLES_OPTION,
    verbose: bool = VERBOSE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Main entry point."""
    args = SimpleNamespace(
        paths=paths,
        check=check,
        file=file,
        include_archive=include_archive,
        fix_tables=fix_tables,
        verbose=verbose,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    files = _collect_files(file, paths, include_archive=include_archive)
    total_fixes_by_type = dict.fromkeys(FIX_TYPES, 0)
    files_fixed = 0

    for filepath in files:
        fixes = _fix_file(filepath, check_only=check, fix_tables=fix_tables)
        if sum(fixes.values()) > 0:
            files_fixed += 1
            if verbose:
                _print_file_fixes(filepath, fixes)
        for fix_type, count in fixes.items():
            total_fixes_by_type[fix_type] += count

    return _print_summary(check, files_fixed, total_fixes_by_type)


# ============================================================================
# Helpers
# ============================================================================


def _collect_files(
    file: Optional[pathlib.Path],
    paths: Optional[List[pathlib.Path]],
    *,
    include_archive: bool,
) -> List[pathlib.Path]:
    """Return the list of docs to process."""
    if file:
        return [file]
    if paths:
        candidates = resolve_doc_paths(REPO_ROOT, paths=paths, repo_root=REPO_ROOT)
    else:
        candidates = resolve_doc_paths(DOCS_ROOT, repo_root=REPO_ROOT)
    if include_archive:
        return candidates
    return [path for path in candidates if '.archive' not in path.parts]


def _print_file_fixes(filepath: pathlib.Path, fixes: dict) -> None:
    """Print per-file fixes."""
    try:
        display_path = filepath.relative_to(DOCS_ROOT)
    except ValueError:
        display_path = filepath
    emit_line(f'{display_path}:')
    for fix_type, count in fixes.items():
        if count > 0:
            emit_line(f'  {fix_type}: {count}')


def _print_summary(check: bool, files_fixed: int, total_fixes_by_type: dict) -> int:
    """Print summary and return exit code."""
    emit_line('\n' + '=' * 80)
    emit_line('SUMMARY')
    emit_line('=' * 80)
    emit_line(f'Files {"checked" if check else "fixed"}: {files_fixed}')
    emit_line('\nFixes by type:')
    for fix_type, count in sorted(total_fixes_by_type.items()):
        if count > 0:
            emit_line(f'  {fix_type}: {count}')

    total_all = sum(total_fixes_by_type.values())
    emit_line(f'\nTotal fixes: {total_all}')

    if check and total_all > 0:
        emit_line('\n[CHECK MODE] Run without --check to apply fixes')
        return 1
    if total_all > 0:
        emit_line('\n[OK] Formatting fixes applied successfully')
        return 0
    emit_line('\n[OK] No formatting issues found')
    return 0


def _fix_list_indentation(content: str) -> Tuple[str, int]:
    """Fix list indentation to use 2-space increments."""
    lines = content.split('\n')
    fixed_lines = []
    fixes = 0

    for line in lines:
        # Match list items with any indentation
        match = re.match(r'^(\s*)([-*+])\s+(.*)$', line)
        if match:
            indent, marker, text = match.groups()
            indent_len = len(indent)

            # Normalize to nearest 2-space multiple
            if indent_len % 2 != 0:
                # Round down to nearest even number
                new_indent = ' ' * (indent_len - 1)
                fixed_lines.append(f'{new_indent}{marker} {text}')
                fixes += 1
            else:
                fixed_lines.append(line)
        else:
            fixed_lines.append(line)

    return '\n'.join(fixed_lines), fixes


def _fix_trailing_whitespace(content: str) -> Tuple[str, int]:
    """Remove trailing whitespace from all lines."""
    lines = content.split('\n')
    fixed_lines = []
    fixes = 0

    for line in lines:
        stripped = line.rstrip()
        if stripped != line:
            fixes += 1
        fixed_lines.append(stripped)

    return '\n'.join(fixed_lines), fixes


def _fix_multiple_blank_lines(content: str) -> Tuple[str, int]:
    """Replace multiple consecutive blank lines with single blank line."""
    # Replace 3+ blank lines with 2
    original = content
    content = re.sub(r'\n\n\n+', '\n\n', content)

    fixes = original.count('\n\n\n') - content.count('\n\n\n')
    return content, fixes


def _fix_line_endings(content: bytes) -> Tuple[bytes, int]:
    """Ensure LF line endings only."""
    crlf_count = content.count(b'\r\n')
    cr_count = content.count(b'\r') - crlf_count
    fixes = crlf_count + max(cr_count, 0)
    if fixes == 0:
        return content, 0
    fixed = content.replace(b'\r\n', b'\n').replace(b'\r', b'\n')
    return fixed, fixes


def _update_fence_state(
    line: str,
    fence: Optional[str],
    fence_len: int,
) -> Tuple[Optional[str], int, bool]:
    """Return updated fenced-block state."""
    match = FENCE_RE.match(line)
    if not match:
        return fence, fence_len, False
    fence_chars = match.group(1)
    if fence is None:
        return fence_chars[0], len(fence_chars), True
    if fence_chars[0] == fence and len(fence_chars) >= fence_len:
        return None, 0, True
    return fence, fence_len, True


def _split_table_cells(line: str) -> List[str]:
    """Split a markdown table row into cells."""
    stripped = line.strip()
    if stripped.startswith('|'):
        stripped = stripped[1:]
    if stripped.endswith('|'):
        stripped = stripped[:-1]
    cells: List[str] = []
    current: List[str] = []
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


def _escape_table_cell(cell: str) -> str:
    """Escape literal pipes inside a table cell."""
    return cell.replace('|', '\\|')


def _normalize_table_headers_and_separators(content: str) -> Tuple[str, int]:
    """Normalize table headers and separators outside fenced blocks."""
    lines = content.split('\n')
    fixed_lines: List[str] = []
    fixes = 0
    fence: Optional[str] = None
    fence_len = 0
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        fence, fence_len, is_fence = _update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None:
            fixed_lines.append(line)
            idx += 1
            continue
        if idx + 1 < len(lines) and '|' in line and TABLE_SEP_RE.match(lines[idx + 1]):
            header = line
            separator = lines[idx + 1]
            indent_match = re.match(r'^(\s*)', header)
            indent = indent_match.group(1) if indent_match else ''
            header_cells = _split_table_cells(header)
            if header_cells:
                normalized_header = (
                    f'{indent}| '
                    + ' | '.join(_escape_table_cell(cell) for cell in header_cells)
                    + ' |'
                )
                if normalized_header != header:
                    fixes += 1
                header = normalized_header
            sep_cells = _split_table_cells(separator)
            normalized_seps: List[str] = []
            for cell in sep_cells:
                stripped = cell.strip()
                left = stripped.startswith(':')
                right = stripped.endswith(':')
                normalized_seps.append(f'{":" if left else ""}---{":" if right else ""}')
            normalized_separator = f'{indent}| ' + ' | '.join(normalized_seps) + ' |'
            if normalized_separator != separator:
                fixes += 1
            fixed_lines.append(header)
            fixed_lines.append(normalized_separator)
            idx += 2
            continue
        fixed_lines.append(line)
        idx += 1
    return '\n'.join(fixed_lines), fixes


def _fix_file(filepath: pathlib.Path, check_only: bool = False, fix_tables: bool = False) -> dict:
    """Fix formatting issues in a single file."""
    try:
        raw = filepath.read_bytes()

        fixes = dict.fromkeys(FIX_TYPES, 0)

        # Apply fixes
        raw, fixes['line_endings'] = _fix_line_endings(raw)
        content = raw.decode('utf-8')
        content, fixes['list_indentation'] = _fix_list_indentation(content)
        content, fixes['trailing_whitespace'] = _fix_trailing_whitespace(content)
        content, fixes['multiple_blank_lines'] = _fix_multiple_blank_lines(content)
        if fix_tables:
            content, fixes['table_separators'] = _normalize_table_headers_and_separators(content)

        total_fixes = sum(fixes.values())

        if total_fixes > 0 and not check_only:
            write_text(filepath, content, encoding='utf-8', newline='\n')

        return fixes

    except Exception as e:
        emit_line(f'Error processing {filepath}: {e}', file=sys.stderr)
        return {}


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
