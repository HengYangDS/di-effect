"""Check documentation formatting issues.

Validates:
- Table formatting and alignment
- Heading structure
- List indentation
- Trailing whitespace
- Chinese/English spacing
"""

# ============================================================================
# Imports
# ============================================================================

import re
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Set

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._doc_utils import resolve_doc_paths
from scripts._shared._doc_utils import resolve_worker_count
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

MAX_ISSUES_PER_FILE = 10
MAX_FILES = 30
DEFAULT_BASELINE = Path('docs/ssot/.format_baseline.txt')
DEFAULT_MAX_JOBS = 8
FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
ORDERED_LIST_SUBITEM_INDENT = 3

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check SSOT documentation formatting.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to check (defaults to docs/ssot).',
)

BASELINE_OPTION = typer.Option(
    str(DEFAULT_BASELINE),
    '--baseline',
    help='Baseline file with known issues to ignore.',
)

UPDATE_BASELINE_OPTION = typer.Option(
    False,
    '--update-baseline',
    help='Write current issues to the baseline file and exit.',
)

NO_BASELINE_OPTION = typer.Option(
    False,
    '--no-baseline',
    help='Ignore baseline file even if it exists.',
)

WARN_ONLY_OPTION = typer.Option(
    False,
    '--warn-only',
    help='Exit with 0 even if issues are found.',
)
JOBS_OPTION = typer.Option(
    0,
    '--jobs',
    '-j',
    help='Number of parallel workers (0 = auto).',
)


@app.command()
def run(
    ctx: typer.Context,
    baseline: str = BASELINE_OPTION,
    update_baseline: bool = UPDATE_BASELINE_OPTION,
    no_baseline: bool = NO_BASELINE_OPTION,
    warn_only: bool = WARN_ONLY_OPTION,
    jobs: int = JOBS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run documentation formatting checks."""
    args = SimpleNamespace(
        baseline=baseline,
        update_baseline=update_baseline,
        no_baseline=no_baseline,
        warn_only=warn_only,
        jobs=jobs,
        paths=paths,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _content_flags(lines: list) -> list:
    """Return content-eligible line flags."""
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
        flags[idx] = True
    return flags


def _check_tables(lines: list, flags: list, filepath: str) -> List[str]:
    """Check table formatting issues."""
    issues = []

    for i, line in enumerate(lines, 1):
        if not flags[i - 1]:
            continue
        # Check for table separator lines
        if re.match(r'^\|[\s\-:|]+\|$', line) and i > 1:
            if not flags[i - 2]:
                continue
            # Check column count consistency
            prev_line = lines[i - 2]
            if prev_line.startswith('|') and '---' not in prev_line:
                prev_cols = prev_line.count('|')
                curr_cols = line.count('|')
                if prev_cols != curr_cols:
                    issues.append(f'{filepath}:{i} - Table column mismatch')

    return issues


def _check_headings(lines: list, flags: list, filepath: str) -> List[str]:
    """Check heading structure."""
    issues = []
    prev_level = 0

    for i, line in enumerate(lines, 1):
        if not flags[i - 1]:
            continue
        if line.startswith('#'):
            # Count heading level
            level = len(line) - len(line.lstrip('#'))

            # Check for space after #
            if level > 0 and len(line) > level and line[level] != ' ':
                issues.append(f'{filepath}:{i} - Missing space after # in heading')

            # Check for heading level jumps (skip more than 1 level)
            if prev_level > 0 and level > prev_level + 1:
                issues.append(f'{filepath}:{i} - Heading level jump from {prev_level} to {level}')

            prev_level = level

    return issues


def _check_lists(lines: list, flags: list, filepath: str) -> List[str]:
    """Check list formatting."""
    issues = []

    for i, line in enumerate(lines, 1):
        if not flags[i - 1]:
            continue
        # Check for list items
        if re.match(r'^(\s*)[-*+]\s', line):
            match = re.match(r'^(\s*)', line)
            if match is None:
                continue
            indent = len(match.group(1))
            # Check if indent is multiple of 2 or 4
            if indent % 2 != 0 and not _is_ordered_list_subitem(lines, i - 1, indent):
                issues.append(f'{filepath}:{i} - Odd list indentation: {indent} spaces')

    return issues


def _is_ordered_list_subitem(lines: list, start_idx: int, indent: int) -> bool:
    """Allow odd indentation for unordered lists nested under ordered lists."""
    if indent < ORDERED_LIST_SUBITEM_INDENT:
        return False
    idx = start_idx - 1
    while idx >= 0:
        candidate = lines[idx].rstrip()
        if not candidate:
            idx -= 1
            continue
        bullet = re.match(r'^(\s*)[-*+]\s', candidate)
        if bullet:
            bullet_indent = len(bullet.group(1))
            if bullet_indent >= indent:
                idx -= 1
                continue
            return False
        match = re.match(r'^(\s*)\d+\.\s', candidate)
        if match is not None:
            parent_indent = len(match.group(1))
            return indent == parent_indent + ORDERED_LIST_SUBITEM_INDENT
        if candidate.startswith(' ' * indent):
            idx -= 1
            continue
        return False
    return False


def _check_whitespace(lines: list, flags: list, filepath: str) -> List[str]:
    """Check whitespace issues."""
    issues = []

    for i, line in enumerate(lines, 1):
        if not flags[i - 1]:
            continue
        # Check for trailing whitespace
        if line.rstrip() != line and not line.endswith('  '):
            # Allow two trailing spaces for markdown line breaks
            issues.append(f'{filepath}:{i} - Trailing whitespace')

        # Check for tabs
        if '\t' in line:
            issues.append(f'{filepath}:{i} - Contains tab character')

    return issues


def _check_chinese_english_spacing(lines: list, flags: list, filepath: str) -> List[str]:
    """Check spacing between Chinese and English text."""
    issues = []

    for i, line in enumerate(lines, 1):
        if not flags[i - 1]:
            continue
        # Skip code blocks and links
        if line.strip().startswith('```') or line.strip().startswith('['):
            continue

        # Check for Chinese followed by English without space
        if re.search(r'[\u4e00-\u9fff][a-zA-Z0-9]', line):
            issues.append(f'{filepath}:{i} - Missing space between Chinese and English')

        # Check for English followed by Chinese without space
        if re.search(r'[a-zA-Z0-9][\u4e00-\u9fff]', line):
            issues.append(f'{filepath}:{i} - Missing space between English and Chinese')

    return issues


def _load_baseline(path: Optional[Path]) -> Set[str]:
    """Load the baseline issue set from disk."""
    if path is None or not path.exists():
        return set()
    try:
        lines = read_text(path, encoding='utf-8').splitlines()
    except OSError:
        return set()
    return {line.strip() for line in lines if line.strip() and not line.strip().startswith('#')}


def _write_baseline(path: Path, issues: List[str]) -> None:
    """Write the baseline issue list to disk."""
    unique = sorted(set(issues))
    text = '\n'.join(unique) + ('\n' if unique else '')
    write_text(path, text, encoding='utf-8', newline='\n', ensure_parent=True)


def _print_header() -> None:
    """Emit the report header."""
    emit_line('=' * 80)
    emit_line('DOCUMENTATION FORMAT CHECK')
    emit_line('=' * 80)
    emit_line()


def _collect_issues(root: Path, docs_dir: Path, paths: List[Path], jobs: int) -> List[str]:
    """Collect formatting issues across markdown files."""
    all_issues: List[str] = []
    md_files = resolve_doc_paths(
        docs_dir,
        paths=paths,
        repo_root=root,
        extensions=('.md',),
    )
    if not md_files:
        return all_issues
    worker_count = resolve_worker_count(jobs, len(md_files), default_max=DEFAULT_MAX_JOBS)
    if worker_count <= 1:
        for md_file in md_files:
            all_issues.extend(_collect_file_issues(md_file, docs_dir))
        return all_issues
    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        future_map = {
            executor.submit(_collect_file_issues, md_file, docs_dir): md_file
            for md_file in md_files
        }
        for future in as_completed(future_map):
            md_file = future_map[future]
            try:
                all_issues.extend(future.result())
            except Exception as exc:
                emit_line(f'Error processing {md_file}: {exc}')
    return all_issues


def _collect_file_issues(md_file: Path, docs_dir: Path) -> List[str]:
    """Collect formatting issues for a single markdown file."""
    content = read_text(md_file, encoding='utf-8')
    filepath = md_file.relative_to(docs_dir).as_posix()
    lines = content.split('\n')
    flags = _content_flags(lines)

    issues: List[str] = []
    issues.extend(_check_tables(lines, flags, filepath))
    issues.extend(_check_headings(lines, flags, filepath))
    issues.extend(_check_lists(lines, flags, filepath))
    issues.extend(_check_whitespace(lines, flags, filepath))
    issues.extend(_check_chinese_english_spacing(lines, flags, filepath))
    return issues


def _update_baseline(baseline_path: Optional[Path], issues: List[str]) -> int:
    """Update the baseline file with current issues."""
    if baseline_path is None:
        emit_line('ERROR: --update-baseline requires a baseline path.')
        return 2
    _write_baseline(baseline_path, issues)
    emit_line(f'Baseline updated: {baseline_path.as_posix()}')
    return 0


def _group_issues(issues: List[str]) -> Dict[str, List[str]]:
    """Group issues by file path."""
    by_file: Dict[str, List[str]] = {}
    for issue in issues:
        file = issue.split(':')[0]
        by_file.setdefault(file, []).append(issue)
    return by_file


def _report_issues(filtered_issues: List[str], ignored: int) -> int:
    """Report issues and return an exit code."""
    if not filtered_issues:
        if ignored:
            emit_line(f'[OK] All format checks passed! (ignored {ignored} baseline issues)')
            return 0
        emit_line('[OK] All format checks passed!')
        return 0

    by_file = _group_issues(filtered_issues)
    emit_line(f'Found {len(filtered_issues)} formatting issues in {len(by_file)} files:\n')

    for file in sorted(by_file.keys())[:MAX_FILES]:
        emit_line(f'\n{file}:')
        for issue in by_file[file][:MAX_ISSUES_PER_FILE]:
            emit_line(f'  {issue.split(":", 1)[1]}')
        if len(by_file[file]) > MAX_ISSUES_PER_FILE:
            emit_line(f'  ... and {len(by_file[file]) - MAX_ISSUES_PER_FILE} more')

    if len(by_file) > MAX_FILES:
        emit_line(f'\n... and {len(by_file) - MAX_FILES} more files')

    if ignored:
        emit_line(f'\nIgnored {ignored} baseline issues.')
    return 1


def _run(args: SimpleNamespace) -> int:
    """Run all format checks."""
    root = repo_root()
    docs_dir = root / 'docs' / 'ssot'
    _print_header()
    all_issues = _collect_issues(root, docs_dir, args.paths, args.jobs)
    baseline_path = None if args.no_baseline else Path(args.baseline)
    baseline = _load_baseline(baseline_path)

    if args.update_baseline:
        return _update_baseline(baseline_path, all_issues)

    filtered_issues = [issue for issue in all_issues if issue not in baseline]
    ignored = len(all_issues) - len(filtered_issues)
    result = _report_issues(filtered_issues, ignored)
    if args.warn_only:
        return 0
    return result


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
