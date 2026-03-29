"""Check documentation formatting issues.

Validates:
- Table formatting and alignment
- Heading structure
- List indentation
- Trailing whitespace
- Code block fences and language identifiers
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

from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import ParameterSource
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.docs.paths import resolve_worker_count
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_ALLOWED_FENCE_LANGS
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_BASELINE_PATH
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_BASH_PROMPT_PREFIXES
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_COMMAND_FENCE_LANGS
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_DEFAULT_MAX_JOBS
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_MAX_FILES
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_MAX_ISSUES_PER_FILE
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_MAX_TABLE_COLS
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_MIN_TABLE_COLS
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

MAX_ISSUES_PER_FILE = DOC_FORMAT_MAX_ISSUES_PER_FILE
MAX_FILES = DOC_FORMAT_MAX_FILES
DEFAULT_BASELINE = DOC_FORMAT_BASELINE_PATH
DEFAULT_MAX_JOBS = DOC_FORMAT_DEFAULT_MAX_JOBS
FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
TABLE_SEP_RE = re.compile(r'^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$')
MIN_TABLE_COLS = DOC_FORMAT_MIN_TABLE_COLS
MAX_TABLE_COLS = DOC_FORMAT_MAX_TABLE_COLS
ORDERED_LIST_SUBITEM_INDENT = DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT
ALLOWED_FENCE_LANGS = set(DOC_FORMAT_ALLOWED_FENCE_LANGS)
COMMAND_FENCE_LANGS = set(DOC_FORMAT_COMMAND_FENCE_LANGS)
BASH_PROMPT_PREFIXES = tuple(DOC_FORMAT_BASH_PROMPT_PREFIXES)
POWERSHELL_PROMPT_PREFIXES = tuple(DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES)

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check SSOT documentation formatting.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to check (defaults to docs).',
)

BASELINE_OPTION = typer.Option(
    None if DEFAULT_BASELINE is None else str(DEFAULT_BASELINE),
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
    baseline: Optional[str] = BASELINE_OPTION,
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
    baseline_is_default = _param_is_default(ctx, 'baseline')
    args = SimpleNamespace(
        baseline=baseline,
        baseline_is_default=baseline_is_default,
        update_baseline=update_baseline,
        no_baseline=no_baseline,
        warn_only=warn_only,
        jobs=jobs,
        paths=paths,
    )
    applied = apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    if 'baseline' in applied:
        args.baseline_is_default = False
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


def _split_table_cells(line: str) -> list:
    """Split a markdown table row into cells."""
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


def _check_tables(lines: list, flags: list, filepath: str) -> List[str]:
    """Check table formatting issues."""
    issues = []
    idx = 0
    while idx < len(lines) - 1:
        if not flags[idx]:
            idx += 1
            continue
        line = lines[idx]
        if '|' in line and flags[idx + 1] and TABLE_SEP_RE.match(lines[idx + 1]):
            header_cells = _split_table_cells(line)
            sep_cells = _split_table_cells(lines[idx + 1])
            col_count = len(header_cells)
            if col_count < MIN_TABLE_COLS or col_count > MAX_TABLE_COLS:
                issues.append(
                    f'{filepath}:{idx + 1} - Table columns {col_count} out of range '
                    f'{MIN_TABLE_COLS}-{MAX_TABLE_COLS}'
                )
            if any(cell == '' for cell in header_cells):
                issues.append(f'{filepath}:{idx + 1} - Table header has empty column labels')
            if len(sep_cells) != col_count:
                issues.append(f'{filepath}:{idx + 2} - Table column mismatch')
            idx += 2
            continue
        idx += 1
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


def _check_code_blocks(lines: list, filepath: str) -> List[str]:
    """Check code block formatting."""
    issues: List[str] = []
    in_frontmatter = bool(lines) and lines[0].strip() == '---'
    in_fence = False
    fence_char = ''
    fence_len = 0
    lang = ''
    lang_line = 0
    block_lines: List[str] = []

    for idx, line in enumerate(lines, 1):
        if in_frontmatter:
            if idx != 1 and line.strip() == '---':
                in_frontmatter = False
            continue
        match = FENCE_RE.match(line)
        if match:
            fence_chars = match.group(1)
            tail = match.group(2).strip() if match.group(2) else ''
            if not in_fence:
                in_fence = True
                fence_char = fence_chars[0]
                fence_len = len(fence_chars)
                block_lines = []
                lang = tail.split()[0] if tail else ''
                lang_line = idx
                if fence_char == '~':
                    issues.append(f'{filepath}:{idx} - Code fences must use backticks, not tildes')
                if not lang:
                    issues.append(f'{filepath}:{idx} - Code fence missing language identifier')
                else:
                    if lang != lang.lower():
                        issues.append(
                            f'{filepath}:{idx} - Code fence language must be lowercase ("{lang}")'
                        )
                    if len(tail.split()) > 1:
                        issues.append(
                            f'{filepath}:{idx} - Code fence language must be a single token'
                        )
                    if lang not in ALLOWED_FENCE_LANGS:
                        issues.append(
                            f'{filepath}:{idx} - Unsupported code fence language "{lang}"'
                        )
                continue
            if fence_chars[0] == fence_char and len(fence_chars) >= fence_len:
                if tail:
                    issues.append(
                        f'{filepath}:{idx} - Closing code fence must not include trailing text'
                    )
                if block_lines:
                    if block_lines[0].strip() == '':
                        issues.append(
                            f'{filepath}:{lang_line} - Code block starts with a blank line'
                        )
                    if block_lines[-1].strip() == '':
                        issues.append(f'{filepath}:{lang_line} - Code block ends with a blank line')
                in_fence = False
                fence_char = ''
                fence_len = 0
                lang = ''
                lang_line = 0
                block_lines = []
                continue
            continue
        if not in_fence:
            continue
        block_lines.append(line)
        stripped = line.lstrip()
        if lang == 'bash':
            if stripped.startswith(BASH_PROMPT_PREFIXES):
                issues.append(f'{filepath}:{idx} - Bash blocks must not include shell prompts')
            if stripped.startswith('>>>'):
                issues.append(f'{filepath}:{idx} - Bash blocks must not include REPL prompts')
        if lang == 'powershell' and stripped.startswith(POWERSHELL_PROMPT_PREFIXES):
            issues.append(f'{filepath}:{idx} - PowerShell blocks must not include shell prompts')

    if in_fence:
        issues.append(f'{filepath}:{lang_line} - Unclosed code fence')

    return issues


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


def _load_baseline(path: Optional[Path], root: Path) -> Optional[Set[str]]:
    """Load the baseline issue set from disk."""
    if path is None or not path.exists():
        return set()
    try:
        lines = read_text(path, encoding='utf-8').splitlines()
    except OSError as exc:
        emit_check_error(
            'Doc format',
            reason='unable to read baseline {0}: {1}'.format(format_path(path, root), exc),
        )
        return None
    return {line.strip() for line in lines if line.strip() and not line.strip().startswith('#')}


def _write_baseline(path: Path, issues: List[str]) -> None:
    """Write the baseline issue list to disk."""
    unique = sorted(set(issues))
    text = '\n'.join(unique) + ('\n' if unique else '')
    write_text(path, text, encoding='utf-8', newline='\n', ensure_parent=True)


def _print_header() -> None:
    """Retained for compatibility; screen output is now report-based."""


def _param_is_default(ctx: typer.Context, param: str) -> bool:
    """Return True when a CLI parameter still uses its declared default."""
    if ctx is None or ParameterSource is None:
        return True
    get_source = getattr(ctx, 'get_parameter_source', None)
    if get_source is None:
        return True
    source = get_source(param)
    if source is None:
        return True
    return source == ParameterSource.DEFAULT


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
                message = 'failed to process {0}: {1}'.format(format_path(md_file, root), exc)
                raise RuntimeError(message) from exc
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
    issues.extend(_check_code_blocks(lines, filepath))
    issues.extend(_check_whitespace(lines, flags, filepath))
    issues.extend(_check_chinese_english_spacing(lines, flags, filepath))
    return issues


def _update_baseline(baseline_path: Optional[Path], issues: List[str]) -> int:
    """Update the baseline file with current issues."""
    if baseline_path is None:
        emit_check_error('Doc format', reason='--update-baseline requires a baseline path')
        return 2
    root = repo_root()
    try:
        _write_baseline(baseline_path, issues)
    except OSError as exc:
        emit_check_error(
            'Doc format',
            reason='failed to write baseline {0}: {1}'.format(
                format_path(baseline_path, root),
                exc,
            ),
        )
        return 2
    emit_check_success(
        'Doc format baseline',
        detail='updated {0} with {1} issue(s)'.format(
            format_path(baseline_path, root),
            len(set(issues)),
        ),
    )
    return 0


def _group_issues(issues: List[str]) -> Dict[str, List[str]]:
    """Group issues by file path."""
    by_file: Dict[str, List[str]] = {}
    for issue in issues:
        file = issue.split(':')[0]
        by_file.setdefault(file, []).append(issue)
    return by_file


def _render_issue_file_bullets(by_file: Dict[str, List[str]]) -> List[str]:
    """Render human-readable issue bullets grouped by file."""
    bullets = []
    visible_files = sorted(by_file)[:MAX_FILES]
    for file_path in visible_files:
        file_issues = by_file[file_path]
        lines = ['{0} ({1} issues)'.format(file_path, len(file_issues))]
        for issue in file_issues[:MAX_ISSUES_PER_FILE]:
            lines.append('  - {0}'.format(issue.split(':', 1)[1].strip()))
        hidden_issue_count = len(file_issues) - min(len(file_issues), MAX_ISSUES_PER_FILE)
        if hidden_issue_count > 0:
            lines.append('  - ... {0} more issue(s)'.format(hidden_issue_count))
        bullets.append('\n'.join(lines))
    hidden_file_count = len(by_file) - len(visible_files)
    if hidden_file_count > 0:
        bullets.append('... {0} more file(s) omitted from screen output'.format(hidden_file_count))
    return bullets


def _render_failure_report(filtered_issues: List[str], ignored: int) -> str:
    """Render one structured documentation format failure report."""
    by_file = _group_issues(filtered_issues)
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Files with issues', len(by_file)),
                ('Issues', len(filtered_issues)),
                ('Ignored baseline issues', ignored),
                ('Max files shown', MAX_FILES),
                ('Max issues shown per file', MAX_ISSUES_PER_FILE),
            ],
        ),
        render_section(
            'Files with issues',
            bullets=_render_issue_file_bullets(by_file),
        ),
        render_section(
            'Hint',
            bullets=[
                'fix Markdown structure, fence, whitespace, and spacing issues before updating the tracked baseline'
            ],
        ),
    ]
    return render_report('Doc format', sections)


def _report_issues(filtered_issues: List[str], ignored: int) -> int:
    """Report issues and return an exit code."""
    if not filtered_issues:
        if ignored:
            emit_check_success(
                'Doc format',
                detail='ignored {0} baseline issue(s)'.format(ignored),
            )
            return 0
        emit_check_success('Doc format')
        return 0

    emit_report(_render_failure_report(filtered_issues, ignored), level='error')
    return 1


def _run(args: SimpleNamespace) -> int:
    """Run all format checks."""
    root = repo_root()
    docs_dir = root / 'docs'
    try:
        all_issues = _collect_issues(root, docs_dir, args.paths, args.jobs)
    except Exception as exc:
        emit_check_error('Doc format', reason=str(exc))
        return 2
    baseline_token = str(getattr(args, 'baseline', '') or '').strip()
    baseline_path = None if args.no_baseline or not baseline_token else Path(baseline_token)
    if baseline_path is not None and not baseline_path.is_absolute():
        baseline_path = root / baseline_path
    baseline_is_default = bool(getattr(args, 'baseline_is_default', False))
    if baseline_path is not None and not baseline_is_default and not baseline_path.exists():
        emit_check_error(
            'Doc format',
            reason='baseline not found: {0}'.format(format_path(baseline_path, root)),
        )
        return 2
    baseline = _load_baseline(baseline_path, root)
    if baseline is None:
        return 2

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
