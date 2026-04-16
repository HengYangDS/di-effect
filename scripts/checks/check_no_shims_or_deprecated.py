"""Fail when shim/re-export/deprecated-alias markers are introduced."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    changed_only=True,
    base=None,
    head='HEAD',
    include_tests=True,
)

_SCAN_SUFFIXES: Sequence[str] = ('.py', '.pyi', '.md', '.toml', '.json', '.yaml', '.yml')
_INCLUDE_PREFIXES: Sequence[str] = (
    'packages/',
    'scripts/',
    'tools/',
    'examples/',
    'tests/',
    'skills/',
)
_ALLOWLISTED_PATHS = frozenset(
    {
        'scripts/checks/check_no_shims_or_deprecated.py',
        'scripts/maintenance/discover_refactor_opportunities.py',
        'scripts/maintenance/refactor_opportunity_scoring.py',
        'scripts/maintenance/generate_abstraction_recommendations.py',
        'tests/unit/scripts/test_discover_refactor_opportunities.py',
    }
)
_MARKERS: Tuple[Tuple[str, Pattern[str]], ...] = (
    (
        'compatibility shim marker',
        re.compile(r'\bcompat(?:ibility)?\s+shim(?:s)?\b', re.IGNORECASE),
    ),
    (
        'shim-layer marker',
        re.compile(r'\bshim\s+layer(?:s)?\b', re.IGNORECASE),
    ),
    (
        're-export marker',
        re.compile(r'\bre-?export(?:ed|s|ing|[-\s]only)?\b', re.IGNORECASE),
    ),
    (
        'deprecated alias marker',
        re.compile(r'\bdeprecated\s+alias(?:es)?\b', re.IGNORECASE),
    ),
    (
        'legacy alias marker',
        re.compile(r'\blegacy\s+alias(?:es)?\b', re.IGNORECASE),
    ),
)
_HUNK_NEW_LINE_RE = re.compile(r'\+(\d+)(?:,\d+)?')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check shim/deprecated-alias markers.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    changed_only: bool = typer.Option(
        _DEFAULTS.changed_only,
        '--changed-only/--full-scope',
        help='Check added lines only (default) or full file scope.',
    ),
    base: Optional[str] = typer.Option(
        _DEFAULTS.base,
        '--base',
        help='Base git ref when --changed-only is enabled.',
    ),
    head: Optional[str] = typer.Option(
        _DEFAULTS.head,
        '--head',
        help='Head git ref when --changed-only is enabled.',
    ),
    include_tests: bool = typer.Option(
        _DEFAULTS.include_tests,
        '--include-tests/--exclude-tests',
        help='Include tests/ targets in scope.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run shim/deprecated marker policy check."""
    args = prepare_cli_args(
        ctx,
        changed_only=changed_only,
        base=base,
        head=head,
        include_tests=include_tests,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run marker check and emit violations."""
    root = repo_root()
    if bool(args.changed_only):
        line_map = _collect_changed_only_lines(
            root=root,
            base=args.base,
            head=args.head,
            include_tests=bool(args.include_tests),
        )
        if line_map is None:
            emit_check_skip(
                'Shim/re-export/deprecated-alias markers',
                reason='unable to resolve changed files',
            )
            return 0
    else:
        line_map = _collect_full_scope_lines(root=root, include_tests=bool(args.include_tests))

    issues = _collect_issues(line_map)
    if issues:
        emit_check_failure_report(
            'Shim/re-export/deprecated-alias markers',
            issues=issues,
            hint='remove shim/re-export/deprecated alias surface instead of extending it',
        )
        return 1
    emit_check_success('Shim/re-export/deprecated-alias markers')
    return 0


def _collect_changed_only_lines(
    *,
    root: Path,
    base: Optional[str],
    head: Optional[str],
    include_tests: bool,
) -> Optional[Dict[str, List[Tuple[int, str]]]]:
    """Collect added lines from changed files."""
    # Use explicit base/head only when caller provides --base.
    # Otherwise, inspect local staged + unstaged changes.
    resolved_base = resolve_diff_base(root, base) if base else None
    if resolved_base:
        changed = git_changed_files(root, resolved_base, head)
    else:
        changed = git_changed_files(root, None, None)
    if changed is None and resolved_base:
        changed = git_changed_files(root, None, None)
    if changed is None:
        return None
    targets = _filter_scan_paths(changed, include_tests=include_tests)
    if not targets:
        return {}

    line_map: Dict[str, List[Tuple[int, str]]] = {}
    if resolved_base:
        _merge_line_map(
            line_map,
            _parse_unified_diff_added_lines(
                _git_diff_patch(root=root, base=resolved_base, head=head, cached=False)
            ),
        )
    else:
        _merge_line_map(
            line_map,
            _parse_unified_diff_added_lines(
                _git_diff_patch(root=root, base=None, head=None, cached=False)
            ),
        )
        _merge_line_map(
            line_map,
            _parse_unified_diff_added_lines(
                _git_diff_patch(root=root, base=None, head=None, cached=True)
            ),
        )

    filtered: Dict[str, List[Tuple[int, str]]] = {}
    for path in targets:
        if path in line_map:
            filtered[path] = line_map[path]
            continue
        full = root / Path(path)
        if not full.exists() or not full.is_file():
            continue
        try:
            lines = read_lines(full, encoding='utf-8')
        except OSError:
            continue
        filtered[path] = [(idx, line) for idx, line in enumerate(lines, 1)]
    return filtered


def _collect_full_scope_lines(
    *, root: Path, include_tests: bool
) -> Dict[str, List[Tuple[int, str]]]:
    """Collect full-file lines for configured scan suffixes."""
    line_map: Dict[str, List[Tuple[int, str]]] = {}
    for path in iter_repo_paths_by_suffix(root, suffixes=tuple(_SCAN_SUFFIXES)):
        rel = _to_rel(root, path)
        if not rel:
            continue
        targets = _filter_scan_paths([rel], include_tests=include_tests)
        if not targets:
            continue
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        line_map[rel] = [(idx, line) for idx, line in enumerate(lines, 1)]
    return line_map


def _collect_issues(line_map: Dict[str, List[Tuple[int, str]]]) -> List[str]:
    """Collect marker issues from path->lines map."""
    issues: List[str] = []
    for path in sorted(line_map):
        if path in _ALLOWLISTED_PATHS:
            continue
        for line_no, text in line_map[path]:
            for label, pattern in _MARKERS:
                if pattern.search(text):
                    issues.append(f'{path}:{line_no} contains {label}')
                    break
    return issues


def _git_diff_patch(
    *,
    root: Path,
    base: Optional[str],
    head: Optional[str],
    cached: bool,
) -> str:
    """Return unified=0 diff patch text."""
    command = ['git', 'diff', '--no-color', '--unified=0']
    if cached and base is None:
        command.append('--cached')
    if base:
        command.append(base)
        if head:
            command.append(head)
    result = run_command(command, cwd=root, check=False, capture_output=True)
    if int(result.returncode) != 0:
        return ''
    return str(result.stdout or '')


def _parse_unified_diff_added_lines(patch: str) -> Dict[str, List[Tuple[int, str]]]:
    """Parse added lines from unified diff patch text."""
    line_map: Dict[str, List[Tuple[int, str]]] = {}
    current = ''
    new_line = 0
    for raw in patch.splitlines():
        line = str(raw)
        if line.startswith('+++ '):
            token = line[4:].strip()
            if token.startswith('b/'):
                token = token[2:]
            current = '' if token == '/dev/null' else normalize_slash_path(token)
            continue
        if line.startswith('@@'):
            match = _HUNK_NEW_LINE_RE.search(line)
            new_line = int(match.group(1)) if match else 0
            continue
        if not current:
            continue
        if line.startswith('+') and not line.startswith('+++'):
            _append_line(line_map, current, new_line, line[1:])
            new_line += 1
            continue
        if line.startswith('-') and not line.startswith('---'):
            continue
        if line.startswith(' '):
            new_line += 1
    return line_map


def _append_line(
    line_map: Dict[str, List[Tuple[int, str]]],
    path: str,
    line_no: int,
    text: str,
) -> None:
    """Append one line entry into a line map."""
    line_map.setdefault(path, []).append((line_no, text))


def _merge_line_map(
    target: Dict[str, List[Tuple[int, str]]],
    source: Dict[str, List[Tuple[int, str]]],
) -> None:
    """Merge path->line maps."""
    for path, rows in source.items():
        target.setdefault(path, []).extend(rows)


def _filter_scan_paths(paths: Sequence[str], *, include_tests: bool) -> List[str]:
    """Filter paths by scope and suffix."""
    out: List[str] = []
    seen = set()
    for raw in paths:
        path = normalize_slash_path(str(raw or '').strip())
        if not path or path in seen:
            continue
        if path in _ALLOWLISTED_PATHS:
            continue
        if not path.endswith(tuple(_SCAN_SUFFIXES)):
            continue
        if not path.startswith(tuple(_INCLUDE_PREFIXES)):
            continue
        if path.startswith('var/'):
            continue
        if '/docs/' in path:
            continue
        if not include_tests and path.startswith('tests/'):
            continue
        seen.add(path)
        out.append(path)
    return out


def _to_rel(root: Path, path: Path) -> str:
    """Return repo-relative path in slash form."""
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        return ''
    return rel.as_posix()


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
