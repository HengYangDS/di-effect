"""Fail when residue-boundary markers are introduced."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import path_stat_token
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import base_ref_option
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import changed_only_option
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import head_ref_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.git.commands.changes import resolve_diff_base
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check residue-boundary markers.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    changed_only: bool = changed_only_option(
        'Check added lines only (default) or full file scope.',
        default=True,
        flags='--changed-only/--full-scope',
    ),
    base: Optional[str] = base_ref_option(
        'Base git ref when --changed-only is enabled.',
        default=None,
    ),
    head: Optional[str] = head_ref_option(
        'Head git ref when --changed-only is enabled.',
        default='HEAD',
    ),
    include_tests: bool = typer.Option(
        True,
        '--include-tests/--exclude-tests',
        help='Include tests/ targets in scope.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run residue-boundary marker policy check."""
    return run_local_prepared_command(
        locals(),
        runner=_run_residue_boundary_check,
    )


# ============================================================================
# Public API
# ============================================================================


@frozen
class _ResidueBoundaryDefaults:
    """Default residue-boundary CLI option values."""

    changed_only: bool = True
    base: Optional[str] = None
    head: str = 'HEAD'
    include_tests: bool = True


def _run_residue_boundary_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    return run_fingerprint_check(
        title=CHECK_TITLE,
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=CACHE_KEY,
        fingerprint_provider=lambda: compute_residue_boundary_fingerprint(
            root,
            changed_only=bool(cli_args.changed_only),
            base=cli_args.base,
            head=cli_args.head,
            include_tests=bool(cli_args.include_tests),
        ),
        run_check=lambda _cache_state: _run_residue_boundary_scan(cli_args, root=root),
    )


def compute_residue_boundary_fingerprint(
    root: Path,
    *,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
    include_tests: bool,
) -> Optional[str]:
    """Return a fingerprint for residue-boundary scan inputs."""
    tokens = [
        f'{CACHE_KEY}:v{CACHE_VERSION}',
        f'changed_only:{int(changed_only)}',
        f'base:{base or ""}',
        f'head:{head or ""}',
        f'include_tests:{int(include_tests)}',
    ]
    tokens.extend(_path_tokens(root, [Path(__file__).resolve()]))
    if changed_only:
        changed = _resolve_changed_paths(root, base=base, head=head)
        if changed is None:
            return None
        targets = _filter_scan_paths(changed, include_tests=include_tests)
        tokens.append('targets:' + '\0'.join(targets))
        tokens.extend(
            _diff_state_tokens(
                root,
                base=base,
                head=head,
                include_tests=include_tests,
            )
        )
        tokens.extend(_path_tokens(root, [root / target for target in targets]))
        return fingerprint_tokens(tokens)

    scan_paths = list(_iter_full_scope_scan_paths(root, include_tests=include_tests))
    tokens.append('targets:' + '\0'.join(sorted(_to_rel(root, path) for path in scan_paths)))
    tokens.extend(_path_tokens(root, scan_paths))
    return fingerprint_tokens(tokens)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_residue_boundary_scan(cli_args: object, *, root: Path) -> int:
    include_tests = bool(getattr(cli_args, 'include_tests', False))
    if bool(getattr(cli_args, 'changed_only', False)):
        line_map = _collect_changed_only_lines(
            root=root,
            base=getattr(cli_args, 'base', None),
            head=getattr(cli_args, 'head', None),
            include_tests=include_tests,
        )
        if line_map is None:
            emit_check_skip(
                CHECK_TITLE,
                reason='unable to resolve changed files',
            )
            return 0
    else:
        line_map = _collect_full_scope_lines(
            root=root,
            include_tests=include_tests,
        )

    issues = _collect_issues(line_map)
    return emit_issue_check_outcome(CHECK_TITLE, issues=issues, hint=CHECK_HINT)


def _resolve_changed_paths(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[str]]:
    resolved_base = resolve_diff_base(root, base) if base else None
    changed = (
        git_changed_files(root, resolved_base, head)
        if resolved_base
        else git_changed_files(
            root,
            None,
            None,
        )
    )
    if changed is None and resolved_base:
        changed = git_changed_files(root, None, None)
    return changed


def _collect_changed_only_lines(
    *,
    root: Path,
    base: Optional[str],
    head: Optional[str],
    include_tests: bool,
) -> Optional[Dict[str, List[Tuple[int, str]]]]:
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

    pathspecs = _diff_scan_pathspecs(include_tests=include_tests)
    line_map: Dict[str, List[Tuple[int, str]]] = {}
    if resolved_base:
        _merge_line_map(
            line_map,
            _parse_unified_diff_added_lines(
                _git_diff_patch(
                    root=root,
                    base=resolved_base,
                    head=head,
                    cached=False,
                    pathspecs=pathspecs,
                )
            ),
        )
    else:
        _merge_line_map(
            line_map,
            _parse_unified_diff_added_lines(
                _git_diff_patch(
                    root=root,
                    base=None,
                    head=None,
                    cached=False,
                    pathspecs=pathspecs,
                )
            ),
        )
        _merge_line_map(
            line_map,
            _parse_unified_diff_added_lines(
                _git_diff_patch(
                    root=root,
                    base=None,
                    head=None,
                    cached=True,
                    pathspecs=pathspecs,
                )
            ),
        )

    filtered: Dict[str, List[Tuple[int, str]]] = {}
    for path in targets:
        if path in line_map:
            filtered[path] = _resolve_worktree_line_rows(root / Path(path), line_map[path])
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


def _resolve_worktree_line_rows(
    path: Path,
    rows: Sequence[Tuple[int, str]],
) -> List[Tuple[int, str]]:
    ordered_rows = sorted(rows, key=lambda item: item[0])
    if not path.exists() or not path.is_file():
        return list(ordered_rows)
    try:
        current_lines = read_lines(path, encoding='utf-8')
    except OSError:
        return list(ordered_rows)
    resolved: List[Tuple[int, str]] = []
    seen = set()
    for line_no, text in ordered_rows:
        if line_no in seen:
            continue
        seen.add(line_no)
        if 1 <= line_no <= len(current_lines):
            resolved.append((line_no, current_lines[line_no - 1]))
            continue
        resolved.append((line_no, text))
    return resolved


def _collect_full_scope_lines(
    *, root: Path, include_tests: bool
) -> Dict[str, List[Tuple[int, str]]]:
    line_map: Dict[str, List[Tuple[int, str]]] = {}
    for path in _iter_full_scope_scan_paths(root, include_tests=include_tests):
        rel = _to_rel(root, path)
        if not rel:
            continue
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        line_map[rel] = [(idx, line) for idx, line in enumerate(lines, 1)]
    return line_map


def _iter_full_scope_scan_paths(root: Path, *, include_tests: bool) -> List[Path]:
    paths: List[Path] = []
    for path in iter_repo_paths_by_suffix(root, suffixes=tuple(_SCAN_SUFFIXES)):
        rel = _to_rel(root, path)
        if not rel:
            continue
        targets = _filter_scan_paths([rel], include_tests=include_tests)
        if not targets:
            continue
        paths.append(path)
    for rel in GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS:
        targets = _filter_scan_paths([rel], include_tests=include_tests)
        if not targets:
            continue
        path = root / Path(rel)
        if not path.exists() or not path.is_file():
            continue
        paths.append(path)
    return paths


def _collect_issues(line_map: Dict[str, List[Tuple[int, str]]]) -> List[str]:
    issues: List[str] = []
    for path in sorted(line_map):
        if path in _ALLOWLISTED_PATHS:
            continue
        path_issue = _path_residue_issue(path)
        if path_issue:
            issues.append(path_issue)
        for line_no, text in line_map[path]:
            scoped_issue = _scoped_line_residue_issue(path, line_no, text)
            if scoped_issue:
                issues.append(scoped_issue)
                continue
            for label, pattern in _MARKERS:
                if pattern.search(text):
                    issues.append(f'{path}:{line_no} contains {label}')
                    break
    return issues


def _path_residue_issue(path: str) -> str:
    normalized = normalize_slash_path(path)
    if normalized.startswith(tuple(_PY36_COMPAT_PATH_PREFIXES)):
        return ''
    if 'py36' in normalized:
        return ''
    if _COMPAT_PATH_RE.search(normalized):
        return f'{normalized}:1 contains non-py36 compat path marker'
    return ''


def _scoped_line_residue_issue(path: str, line_no: int, text: str) -> str:
    if not path.startswith(tuple(_OWNER_ALIAS_SCOPE_PREFIXES)):
        return ''
    if _OWNER_ALIAS_RE.search(text):
        return f'{path}:{line_no} contains retired responsible-agent alias marker'
    return ''


def _git_diff_patch(
    *,
    root: Path,
    base: Optional[str],
    head: Optional[str],
    cached: bool,
    pathspecs: Sequence[str] = (),
) -> str:
    command = ['git', 'diff', '--no-color', '--unified=0']
    if cached and base is None:
        command.append('--cached')
    if base:
        command.append(base)
        if head:
            command.append(head)
    if pathspecs:
        command.append('--')
        command.extend(pathspecs)
    result = run_command(command, cwd=root, check=False, capture_output=True)
    if int(command_exit_code(result)) != 0:
        return ''
    return str(result.stdout or '')


def _diff_state_tokens(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
    include_tests: bool,
) -> Tuple[str, ...]:
    resolved_base = resolve_diff_base(root, base) if base else None
    pathspecs = _diff_scan_pathspecs(include_tests=include_tests)
    tokens: List[str] = []
    if resolved_base:
        tokens.append(
            'diff:'
            + _git_diff_raw(
                root,
                base=resolved_base,
                head=head,
                cached=False,
                pathspecs=pathspecs,
            )
        )
        return tuple(tokens)
    tokens.append(
        'diff:' + _git_diff_raw(root, base=None, head=None, cached=False, pathspecs=pathspecs)
    )
    tokens.append(
        'cached:' + _git_diff_raw(root, base=None, head=None, cached=True, pathspecs=pathspecs)
    )
    return tuple(tokens)


def _git_diff_raw(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
    cached: bool,
    pathspecs: Sequence[str],
) -> str:
    command = ['git', 'diff', '--raw', '--ignore-cr-at-eol']
    if cached and base is None:
        command.append('--cached')
    if base:
        command.append(base)
        if head:
            command.append(head)
    if pathspecs:
        command.append('--')
        command.extend(pathspecs)
    result = run_command(command, cwd=root, check=False, capture_output=True)
    if int(command_exit_code(result)) != 0:
        return ''
    return str(result.stdout or '')


def _path_tokens(root: Path, paths: Iterable[Path]) -> Tuple[str, ...]:
    tokens: List[str] = []
    for path in sorted({item.resolve() for item in paths}, key=lambda item: item.as_posix()):
        rel = _to_rel(root, path) or path.as_posix()
        token = path_stat_token(path, label=rel)
        tokens.append(token or f'{rel}:missing')
    return tuple(tokens)


def _diff_scan_pathspecs(*, include_tests: bool) -> Tuple[str, ...]:
    pathspecs: List[str] = []
    for prefix in _INCLUDE_PREFIXES:
        if not include_tests and prefix == 'tests/':
            continue
        pathspecs.append(f'{prefix.rstrip("/")}/**')
    return tuple(pathspecs)


def _parse_unified_diff_added_lines(patch: str) -> Dict[str, List[Tuple[int, str]]]:
    line_map: Dict[str, List[Tuple[int, str]]] = {}
    current = ''
    new_line = 0
    for raw in patch.splitlines():
        line = str(raw)
        if line.startswith('+++ '):
            token = line[4:].strip()
            if token.startswith('b/'):
                token = token[2:]
            current = '' if token == '/dev/null' else normalize_slash_path(token)  # noqa: S105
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
    line_map.setdefault(path, []).append((line_no, text))


def _merge_line_map(
    target: Dict[str, List[Tuple[int, str]]],
    source: Dict[str, List[Tuple[int, str]]],
) -> None:
    for path, rows in source.items():
        target.setdefault(path, []).extend(rows)


def _filter_scan_paths(paths: Sequence[str], *, include_tests: bool) -> List[str]:
    out: List[str] = []
    seen = set()
    for raw in paths:
        path = normalize_slash_path(str(raw or '').strip())
        if not path or path in seen:
            continue
        if path in _ALLOWLISTED_PATHS:
            continue
        if not (
            path.endswith(tuple(_SCAN_SUFFIXES)) or path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS
        ):
            continue
        if not path.startswith(tuple(_INCLUDE_PREFIXES)):
            continue
        if path.startswith('var/'):
            continue
        if not include_tests and path.startswith('tests/'):
            continue
        seen.add(path)
        out.append(path)
    return out


def _to_rel(root: Path, path: Path) -> str:
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        return ''
    return rel.as_posix()


# ============================================================================
# Module State
# ============================================================================

_DEFAULTS = _ResidueBoundaryDefaults()
DEFAULT_INCLUDE_TESTS = bool(_DEFAULTS.include_tests)
CHECK_TITLE = 'Residue boundary'
CHECK_HINT = 'remove residue surface instead of extending it'
CACHE_ENV = 'DI_EFFECT_RESIDUE_BOUNDARY_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_RESIDUE_BOUNDARY_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/residue_boundary.json')
CACHE_KEY = 'residue-boundary'
_SCAN_SUFFIXES: Sequence[str] = ('.py', '.pyi', '.md', '.toml', '.json', '.yaml', '.yml')
_INCLUDE_PREFIXES: Sequence[str] = (
    'packages/',
    'tools/',
    'examples/',
    'tests/',
    'skills/',
    '.githooks/',
)
_ALLOWLISTED_PATHS = frozenset(
    {
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/boundaries/residue.py',
    }
)
_OWNER_ALIAS_SCOPE_PREFIXES: Sequence[str] = (
    'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/sync/opportunity/',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/skill_discovery/',
    'tests/unit/di_effect_tooling/work_tracking/sync/',
    'tests/unit/di_effect_tooling/repo/opportunity/',
    'tests/unit/di_effect_tooling/repo/skill_discovery/',
)
_PY36_COMPAT_PATH_PREFIXES: Sequence[str] = (
    'packages/di-effect-compat/',
    'tests/unit/di_effect_compat/',
)
_COMPAT_PATH_RE = re.compile(r'(^|[/_.-])compat(?:ibility)?([/_.-]|$)')
_OWNER_ALIAS_RE = re.compile(r'--owner\b|\bowner\b')
_MARKERS: Tuple[Tuple[str, re.Pattern], ...] = (
    (
        'residue-boundary marker',
        re.compile(r'\bcompat(?:ibility)?\s+shim(?:s)?\b', re.IGNORECASE),
    ),
    (
        'forwarding-layer marker',
        re.compile(r'\bshim\s+layer(?:s)?\b', re.IGNORECASE),
    ),
    (
        'forwarding-only marker',
        re.compile(r'\bre-?export(?:ed|s|ing|[-\s]only)?\b', re.IGNORECASE),
    ),
    (
        'obsolete-alias marker',
        re.compile(r'\bdeprecated\s+alias(?:es)?\b', re.IGNORECASE),
    ),
    (
        'retired-alias marker',
        re.compile(r'\bretired\s+alias(?:es)?\b', re.IGNORECASE),
    ),
    (
        'non-py36 compat module marker',
        re.compile(r'\bdi_effect_tooling\.repo\.compat\b'),
    ),
    (
        'non-py36 compat path marker',
        re.compile(r'\b(?:repo|cli)/compat\b'),
    ),
    (
        'split compat path segment marker',
        re.compile(r"(?:Path\([^)]*['\"]compat['\"]|/\s*['\"]compat['\"])"),
    ),
    (
        'compat-cli-option marker',
        re.compile(r'--compat-[a-z0-9-]+'),
    ),
    (
        'compat-provider marker',
        re.compile(r'\bcompat-provider\b'),
    ),
    (
        'compatibility-option marker',
        re.compile(
            r'\bDeprecated compatibility option\b|\bcompatibility flag\b|\bcompatibility-only fallback\b',
            re.IGNORECASE,
        ),
    ),
    (
        'root-scripts fixture marker',
        re.compile(r"\btmp_path\s*/\s*['\"]scripts['\"]"),
    ),
)
_HUNK_NEW_LINE_RE = re.compile(r'\+(\d+)(?:,\d+)?')

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
