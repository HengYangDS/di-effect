"""Fail when residue-boundary markers are introduced."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from re import Pattern
from collections.abc import Iterable, Sequence
from typing import Annotated

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import path_content_token
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.git.commands.changes import git_changed_files, resolve_diff_base
from di_effect_tooling.process.commands.execution.run import run_command as execute_process_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.governance.residue-boundary')
_EXPLICIT_OPTIONS = {
    'changed_only': ('--changed-only', '--full-scope'),
    'base': ('--base',),
    'head': ('--head',),
    'include_tests': ('--include-tests', '--exclude-tests'),
}

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check residue-boundary markers.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    *,
    changed_only: Annotated[
        bool,
        cyclopts.Parameter(
            name='--changed-only',
            negative='--full-scope',
            help='Check added lines only (default) or full file scope.',
            show_default=False,
        ),
    ] = True,
    base: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--base',
            help='Base git ref when --changed-only is enabled.',
            show_default=False,
        ),
    ] = None,
    head: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--head',
            help='Head git ref when --changed-only is enabled.',
            show_default=False,
        ),
    ] = 'HEAD',
    include_tests: Annotated[
        bool,
        cyclopts.Parameter(
            name='--include-tests',
            negative='--exclude-tests',
            help='Include tests/ targets in scope.',
            show_default=False,
        ),
    ] = True,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='TOML table path for config defaults.',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run residue-boundary marker policy check."""
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    return run(args)


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the residue-boundary marker policy check from a prepared namespace."""
    return _run_residue_boundary_check(args)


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
    base: str | None,
    head: str | None,
    include_tests: bool,
) -> str | None:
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
    base: str | None,
    head: str | None,
) -> list[str] | None:
    resolved_base = resolve_diff_base(root, base) if base else None
    changed = git_changed_files(root, resolved_base, head) if resolved_base else None
    if changed is not None:
        return changed
    return git_changed_files(root, None, None)


def _collect_changed_only_lines(
    *,
    root: Path,
    base: str | None,
    head: str | None,
    include_tests: bool,
) -> dict[str, list[tuple[int, str]]] | None:
    # Use explicit base/head only when caller provides --base.
    # Otherwise, inspect local staged + unstaged changes.
    resolved_base = resolve_diff_base(root, base) if base else None
    changed = _resolve_changed_paths(root, base=base, head=head)
    if changed is None:
        return None
    targets = _filter_scan_paths(changed, include_tests=include_tests)
    if not targets:
        return {}

    pathspecs = _diff_scan_pathspecs(include_tests=include_tests)
    line_map: dict[str, list[tuple[int, str]]] = {}
    diff_requests = (
        ((resolved_base, head, False),)
        if resolved_base
        else ((None, None, False), (None, None, True))
    )
    for diff_base, diff_head, cached in diff_requests:
        patch = _git_diff_patch(
            root=root,
            base=diff_base,
            head=diff_head,
            cached=cached,
            pathspecs=pathspecs,
        )
        _merge_line_map(line_map, _parse_unified_diff_added_lines(patch))

    filtered: dict[str, list[tuple[int, str]]] = {}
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
    rows: Sequence[tuple[int, str]],
) -> list[tuple[int, str]]:
    ordered_rows = sorted(rows, key=lambda item: item[0])
    if not path.exists() or not path.is_file():
        return list(ordered_rows)
    try:
        current_lines = read_lines(path, encoding='utf-8')
    except OSError:
        return list(ordered_rows)
    resolved: list[tuple[int, str]] = []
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
) -> dict[str, list[tuple[int, str]]]:
    line_map: dict[str, list[tuple[int, str]]] = {}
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


def _iter_full_scope_scan_paths(root: Path, *, include_tests: bool) -> list[Path]:
    paths: list[Path] = []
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


def _collect_issues(line_map: dict[str, list[tuple[int, str]]]) -> list[str]:
    issues: list[str] = []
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
            active_epoch_issue = _active_epoch_residue_issue(path, line_no, text)
            if active_epoch_issue:
                issues.append(active_epoch_issue)
                continue
            if _is_active_document_surface(path):
                continue
            for label, pattern in _MARKERS:
                if pattern.search(text):
                    issues.append(f'{path}:{line_no} contains {label}')
                    break
    return issues


def _path_residue_issue(path: str) -> str:
    normalized = normalize_slash_path(path)
    if normalized.startswith(tuple(_FOUNDATION_COMPAT_PATH_PREFIXES)):
        return ''
    if 'python312' in normalized:
        return ''
    if _COMPAT_PATH_RE.search(normalized):
        return f'{normalized}:1 contains retired compat path marker'
    return ''


def _scoped_line_residue_issue(path: str, line_no: int, text: str) -> str:
    if not path.startswith(tuple(_OWNER_ALIAS_SCOPE_PREFIXES)):
        return ''
    if _OWNER_ALIAS_RE.search(text):
        return f'{path}:{line_no} contains retired responsible-agent alias marker'
    return ''


def _active_epoch_residue_issue(path: str, line_no: int, text: str) -> str:
    if path.startswith(tuple(_ACTIVE_EPOCH_EXCLUDED_PREFIXES)):
        return ''
    if _ACTIVE_PYTHON36_SUPPORT_RE.search(text):
        return f'{path}:{line_no} contains retired Python 3.6 support marker'
    if _ACTIVE_PY36_RE.search(text):
        return f'{path}:{line_no} contains retired py36 support marker'
    if _ACTIVE_PYDANTIC1_RE.search(text):
        return f'{path}:{line_no} contains retired Pydantic 1 support marker'
    if _ACTIVE_TYPING_BACKPORT_GUIDANCE_RE.search(text):
        return f'{path}:{line_no} contains retired typing backport guidance marker'
    if _ACTIVE_TYPING_BACKPORT_EXECUTABLE_LANE_RE.search(text):
        return f'{path}:{line_no} contains retired typing backport executable lane marker'
    alias_issue = _active_alias_residue_issue(path, line_no, text)
    if alias_issue:
        return alias_issue
    return ''


def _active_alias_residue_issue(path: str, line_no: int, text: str) -> str:
    for label, pattern in _ACTIVE_ALIAS_RESIDUE_PATTERNS:
        if pattern.search(text):
            return f'{path}:{line_no} contains {label}'
    return ''


def _is_active_document_surface(path: str) -> bool:
    return path.startswith(tuple(_ACTIVE_DOCUMENT_PREFIXES))


def _git_diff_patch(
    *,
    root: Path,
    base: str | None,
    head: str | None,
    cached: bool,
    pathspecs: Sequence[str] = (),
) -> str:
    return _git_diff_output(
        root,
        options=('--no-color', '--unified=0'),
        base=base,
        head=head,
        cached=cached,
        pathspecs=pathspecs,
    )


def _diff_state_tokens(
    root: Path,
    *,
    base: str | None,
    head: str | None,
    include_tests: bool,
) -> tuple[str, ...]:
    resolved_base = resolve_diff_base(root, base) if base else None
    pathspecs = _diff_scan_pathspecs(include_tests=include_tests)
    if resolved_base:
        return (
            'diff:'
            + _git_diff_raw(
                root,
                base=resolved_base,
                head=head,
                cached=False,
                pathspecs=pathspecs,
            ),
        )
    return (
        'diff:' + _git_diff_raw(root, base=None, head=None, cached=False, pathspecs=pathspecs),
        'cached:' + _git_diff_raw(root, base=None, head=None, cached=True, pathspecs=pathspecs),
    )


def _git_diff_raw(
    root: Path,
    *,
    base: str | None,
    head: str | None,
    cached: bool,
    pathspecs: Sequence[str],
) -> str:
    return _git_diff_output(
        root,
        options=('--raw', '--ignore-cr-at-eol'),
        base=base,
        head=head,
        cached=cached,
        pathspecs=pathspecs,
    )


def _git_diff_output(
    root: Path,
    *,
    options: Sequence[str],
    base: str | None,
    head: str | None,
    cached: bool,
    pathspecs: Sequence[str],
) -> str:
    command = ['git', 'diff', *options]
    if cached and base is None:
        command.append('--cached')
    if base:
        command.append(base)
        if head:
            command.append(head)
    if pathspecs:
        command.append('--')
        command.extend(pathspecs)
    result = execute_process_command(command, cwd=root, check=False, capture_output=True)
    if int(command_exit_code(result)) != 0:
        return ''
    return str(result.stdout or '')


def _path_tokens(root: Path, paths: Iterable[Path]) -> tuple[str, ...]:
    tokens: list[str] = []
    for path in sorted({item.resolve() for item in paths}, key=lambda item: item.as_posix()):
        rel = _to_rel(root, path) or path.as_posix()
        token = path_content_token(path, root=root)
        tokens.append(token or f'{rel}:missing')
    return tuple(tokens)


def _diff_scan_pathspecs(*, include_tests: bool) -> tuple[str, ...]:
    return tuple(
        f'{prefix.rstrip("/")}/**'
        for prefix in _INCLUDE_PREFIXES
        if include_tests or prefix != 'tests/'
    )


def _parse_unified_diff_added_lines(patch: str) -> dict[str, list[tuple[int, str]]]:
    line_map: dict[str, list[tuple[int, str]]] = {}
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
            line_map.setdefault(current, []).append((new_line, line[1:]))
            new_line += 1
            continue
        if line.startswith('-') and not line.startswith('---'):
            continue
        if line.startswith(' '):
            new_line += 1
    return line_map


def _merge_line_map(
    target: dict[str, list[tuple[int, str]]],
    source: dict[str, list[tuple[int, str]]],
) -> None:
    for path, rows in source.items():
        target.setdefault(path, []).extend(rows)


def _filter_scan_paths(paths: Sequence[str], *, include_tests: bool) -> list[str]:
    out: list[str] = []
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

CHECK_TITLE = 'Residue boundary'
CHECK_HINT = 'remove residue surface instead of extending it'
CACHE_ENV = 'DI_EFFECT_RESIDUE_BOUNDARY_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_RESIDUE_BOUNDARY_CACHE_PATH'
CACHE_VERSION = 2
DEFAULT_CACHE_PATH = Path('var/cache/repo/residue_boundary.json')
CACHE_KEY = 'residue-boundary'
_SCAN_SUFFIXES: Sequence[str] = ('.py', '.pyi', '.md', '.toml', '.json', '.yaml', '.yml')
_INCLUDE_PREFIXES: Sequence[str] = (
    'packages/',
    'tools/',
    'examples/',
    'tests/',
    'skills/',
    '.config/ci/',
    '.githooks/',
    'docs/adr/accepted/',
    'docs/adr/templates/',
    'docs/guides/data-platform/',
    'docs/operations/blueprint/',
    'docs/planning/design-prep/',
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
_FOUNDATION_COMPAT_PATH_PREFIXES: Sequence[str] = (
    'packages/di-effect-foundation/',
    'tests/unit/di_effect_foundation/',
)
_COMPAT_PATH_RE = re.compile(r'(^|[/_.-])compat(?:ibility)?([/_.-]|$)')
_OWNER_ALIAS_RE = re.compile(r'--owner\b|\bowner\b')
_ACTIVE_DOCUMENT_PREFIXES: Sequence[str] = (
    'docs/adr/accepted/',
    'docs/adr/templates/',
    'docs/guides/data-platform/',
    'docs/operations/blueprint/',
    'docs/planning/design-prep/',
)
_ACTIVE_EPOCH_EXCLUDED_PREFIXES: Sequence[str] = (
    'tests/',
    'openspec/changes/archive/',
    'docs/release',
    'docs/changelog',
)
_ACTIVE_PYTHON36_SUPPORT_RE = re.compile(
    r'\b(?:Python\s+3\.6(?:[-+]\d?\.?\d*)?|3\.6-3\.13)\b',
    re.I,
)
_ACTIVE_PY36_RE = re.compile(r'\bpy36\+?(?:-safe)?\b', re.I)
_ACTIVE_PYDANTIC1_RE = re.compile(r'\bpydantic(?:\s+v?1|1)\b', re.I)
_ACTIVE_TYPING_BACKPORT_GUIDANCE_RE = re.compile(
    r'\btyping_extensions\b.*\bonly\s+when\b|\bonly\s+when\b.*\btyping_extensions\b',
    re.I,
)
_ACTIVE_TYPING_BACKPORT_EXECUTABLE_LANE_RE = re.compile(
    r'\b(?:'
    r'typing_backport_canonical_module|'
    r'required_typing_backport_dependency|'
    r'typing_extensions_import_text_scan_hints|'
    r'packages_using_typing_extensions|'
    r'uses_typing_extensions'
    r')\b'
)
_ACTIVE_CONTROL_PLANE_SESSION_ALIAS_RE = re.compile(
    r'\bdescribe_shared_checkout_session_conflict\b|'
    r'\bfor compatibility with older session-guard callers\b'
)
_ACTIVE_TML_CONFIG_ALIAS_RE = re.compile(r"['\"]\.tml['\"]")
_ACTIVE_JSON_CONFIG_SECTION_COMPAT_RE = re.compile(
    r'\bConfig section or JSON key path\b|\bJSON key path(?: only for compatibility)?\b'
)
_ACTIVE_BOOTSTRAP_CONFIG_NOOP_RE = re.compile(
    r'\bCompatibility no-op retained\b|\bstable invocation surfaces\b',
    re.I,
)
_ACTIVE_MCP_AUTH_TOKEN_FALLBACK_RE = re.compile(
    r'\buse_mcp_auth_token_fallback\b|'
    r'\bused_mcp_auth_token_fallback\b|'
    r'--use-mcp-auth-token-fallback\b|'
    r'--no-mcp-auth-token-fallback\b|'
    r'\bWORK_TRACKING_MCP_FALLBACK_OPTION_HELP\b|'
    r'\b[A-Z0-9_]*USE_MCP_AUTH_FALLBACK(?:_ENV)?\b|'
    r'\bDI_EFFECT_POLICY_WORK_TRACKING_[A-Z0-9_]*MCP_AUTH_FALLBACK\b|'
    r'\btoken_fallback_applied\b|'
    r'\burl_fallback_applied\b|'
    r'\b_fallback_metadata\b'
)
_ACTIVE_CI_GITLAB_SKIP_ALIAS_RE = re.compile(r'--skip-gitlab-ci-lint\b|\bskip_gitlab_ci_lint\b')
_ACTIVE_SECTION_GOVERNANCE_CHECK_NOOP_RE = re.compile(
    r'\brepo check governance (?:root-)?sections --check\b|'
    r'\bRetained for CLI compatibility; check-only is the default behavior\b'
)
_ACTIVE_WORKFLOW_RUNTIME_NOOP_PROVIDER_RE = re.compile(
    r'\bnoop-fallback\b|'
    r'\bRuntime (?:init|health check|autopilot) \(noop\)|'
    r'\bruntime_provider\s*=\s*[\'"]noop[\'"]|'
    r'[\'"]runtime_provider[\'"]\s*:\s*[\'"]noop[\'"]|'
    r'[\'"]noop[\'"]\s*:\s*\{'
)
_ACTIVE_GITHOOK_ENV_FALLBACK_RE = re.compile(
    r'\.githooks/_hook/repo/env\.py\b|'
    r'\b_hook\.repo\.env\b|'
    r'\b_fallback_read_hook_text_lines\b|'
    r'\b_fallback_merge_process_env\b|'
    r'\b_fallback_load_env_file\b|'
    r'\b_fallback_resolve_tools_env_file\b|'
    r'\b_FALLBACKS\b'
)
_ACTIVE_CONTROL_PLANE_PROJECT_RESIDUE_RE = re.compile(
    r'\bdi_effect_cli\.control_plane\.commands\.operations\.authority_sync\b|'
    r'\blegacy_work_tracking_sync_removed\b|'
    r'\bcontrol-plane\.project\b|'
    r'\b_RETIRED_PROJECTION_MESSAGE\b|'
    r'\bExternal authority projection is not available\b'
)
_ACTIVE_GLOBAL_REGISTRY_FAILURE_SHELL_RE = re.compile(
    r'\bset_map_backend_mode\b|'
    r'\breset_map_backend_selection\b|'
    r'\bregister_config_loader\b|'
    r'\blist_config_loaders\b|'
    r'\breset_config_loaders\b|'
    r'\bregister_config_source\b|'
    r'\blist_config_sources\b|'
    r'\breset_config_sources\b|'
    r'\bGlobal map backend selection was removed\b|'
    r'\bGlobal config loader registry was removed\b|'
    r'\bGlobal config source registry was removed\b'
)
_ACTIVE_CDC_FIELD_ALIAS_FAILURE_SHELL_RE = re.compile(
    r'\b_reject_deprecated_fields\b|'
    r'\bcdc event contains deprecated fields\b|'
    r"['\"]op_type['\"]|"
    r"['\"]op_ts['\"]|"
    r"['\"]payload_hash['\"]"
)
_ACTIVE_LEGACY_AST_LITERAL_FALLBACK_RE = re.compile(
    r'\bast\.(?:Str|NameConstant|Num|Bytes|Index)\b|'
    r'\bgetattr\(\s*[^,\n]+,\s*[\'"]s[\'"](?:\s*,|\s*\))'
)
_ACTIVE_DOCOS_REGISTRY_LEGACY_KEY_RE = re.compile(
    r'\bcurrent or legacy payload keys\b|'
    r"\blegacy_key\s+in\s+\(['\"]docs['\"],\s*['\"]entries['\"]\)|"
    r'\bBackward compat:\s*\[\[entries\]\]\s+key still works\b'
)
_ACTIVE_DECISION_LEDGER_LEGACY_IMPACT_RE = re.compile(
    r'\bLEGACY_LEDGER_CELLS\b|'
    r'\b_LEGACY_LEDGER_COLUMN_COUNT\b|'
    r'\b_ledger_impact_migration_only\b|'
    r'\bimpact_added_without_core_change\b|'
    r'\beither legacy or canonical ledger cells\b|'
    r'\bschema-only migration that adds missing ledger Impact cells\b'
)
_ACTIVE_DOC_LINKS_RETIRED_SPEC_KEY_RE = re.compile(
    r'^\s*spec:\s*(?:\./)?openspec/specs/[A-Za-z0-9_.<>-]+/spec\.md\b'
)
_ACTIVE_DOC_REDIRECT_MAPPING_SOURCE_ALIAS_RE = re.compile(r'\bCompatibilityMappingSource\b')
_OPTIONAL_PYDANTIC_COMPAT_IMPORT_ALIAS_RE = re.compile(
    r'\bimport\s+di_effect_core\.optional\.frameworks\.pydantic\s+as\s+compat\b'
)
_RETIRED_PYTHON_MODULE_COMMAND_RE = re.compile(
    r'\bpython\s+-m\s+(?:'
    r'di_effect_cli\.doctor\s+control-plane\b|'
    r'di_effect_cli\.doctor(?=\s*(?:[\'"`)]|$))|'
    r'di_effect_tooling\.repo\.autonomy\.runtime\.single_agent|'
    r'di_effect_tooling\.repo\.temporal_runtime(?:\.(?:admin|governance_cycle|schedules|worker))?|'
    r'di_effect_tooling\.python\.cli\.mypy(?:\.__init__)?|'
    r'di_effect_tooling\.docs\.quality\.markdown\.lint_runtime|'
    r'di_effect_tooling\.mcp|'
    r'di_effect_tooling\.repo\.commands\.checks\.(?:'
    r'cli\.(?:config|inventory|framework|json_rendering)|'
    r'compat\.imports|'
    r'config\.format\.(?:selection|template_schema)|'
    r'config\.automation\.quality_tooling_inventory|'
    r'governance\.language\.naming|'
    r'governance\.policy\.surfaces\.(?:'
    r'governance_fact_access|command_kernel_boundaries|'
    r'execution_surface_private_access|text_boundary_usage|command_literals'
    r')|'
    r'paths\.resolution|'
    r'runtime\.execution_boundary'
    r')|'
    r'di_effect_tooling\.repo\.commands\.run\.(?:'
    r'analysis\.(?:architecture_graphs|grimp|pyan|pyreverse)|'
    r'python\.style\.ruff|'
    r'docs\.mermaid\.(?:render|layout_compare)|'
    r'quality\.audits\.(?:strict|advisory)|'
    r'quality\.scoped_pre_commit|'
    r'runtime\.(?:integration\.(?:stack|suite)|wsgi_service)|'
    r'work_tracking\.runtime\.provider|'
    r'workspace\.ide\.apply'
    r')'
    r')\b'
)
_ACTIVE_ALIAS_RESIDUE_PATTERNS: tuple[tuple[str, Pattern[str]], ...] = (
    ('retired control-plane session alias marker', _ACTIVE_CONTROL_PLANE_SESSION_ALIAS_RE),
    ('retired config extension alias marker', _ACTIVE_TML_CONFIG_ALIAS_RE),
    ('retired JSON config section marker', _ACTIVE_JSON_CONFIG_SECTION_COMPAT_RE),
    ('retired bootstrap config no-op marker', _ACTIVE_BOOTSTRAP_CONFIG_NOOP_RE),
    ('retired MCP auth-token fallback marker', _ACTIVE_MCP_AUTH_TOKEN_FALLBACK_RE),
    ('retired CI GitLab skip alias marker', _ACTIVE_CI_GITLAB_SKIP_ALIAS_RE),
    ('retired section-governance check no-op marker', _ACTIVE_SECTION_GOVERNANCE_CHECK_NOOP_RE),
    ('retired workflow runtime noop provider marker', _ACTIVE_WORKFLOW_RUNTIME_NOOP_PROVIDER_RE),
    ('retired githook env fallback marker', _ACTIVE_GITHOOK_ENV_FALLBACK_RE),
    ('retired control-plane project marker', _ACTIVE_CONTROL_PLANE_PROJECT_RESIDUE_RE),
    ('retired global registry failure shell marker', _ACTIVE_GLOBAL_REGISTRY_FAILURE_SHELL_RE),
    ('retired CDC field alias failure shell marker', _ACTIVE_CDC_FIELD_ALIAS_FAILURE_SHELL_RE),
    ('retired Python AST literal fallback marker', _ACTIVE_LEGACY_AST_LITERAL_FALLBACK_RE),
    ('retired DocOS registry legacy key marker', _ACTIVE_DOCOS_REGISTRY_LEGACY_KEY_RE),
    (
        'retired decision-ledger legacy impact migration marker',
        _ACTIVE_DECISION_LEDGER_LEGACY_IMPACT_RE,
    ),
    ('retired active-doc links.spec marker', _ACTIVE_DOC_LINKS_RETIRED_SPEC_KEY_RE),
    (
        'retired doc redirect mapping source alias marker',
        _ACTIVE_DOC_REDIRECT_MAPPING_SOURCE_ALIAS_RE,
    ),
)
_MARKERS: tuple[tuple[str, Pattern[str]], ...] = (
    ('residue-boundary marker', re.compile(r'\bcompat(?:ibility)?\s+shim(?:s)?\b', re.I)),
    ('forwarding-layer marker', re.compile(r'\bshim\s+layer(?:s)?\b', re.I)),
    ('forwarding-only marker', re.compile(r'\bre-?export(?:ed|s|ing|[-\s]only)?\b', re.I)),
    ('obsolete-alias marker', re.compile(r'\bdeprecated\s+alias(?:es)?\b', re.I)),
    ('retired-alias marker', re.compile(r'\bretired\s+alias(?:es)?\b', re.I)),
    ('retired compat module marker', re.compile(r'\bdi_effect_tooling\.repo\.compat\b')),
    ('retired compat path marker', re.compile(r'\b(?:repo|cli)/compat\b')),
    (
        'split compat path segment marker',
        re.compile(r"(?:Path\([^)]*['\"]compat['\"]|/\s*['\"]compat['\"])"),
    ),
    ('compat-cli-option marker', re.compile(r'--compat-[a-z0-9-]+')),
    ('compat-provider marker', re.compile(r'\bcompat-provider\b')),
    (
        'compatibility-option marker',
        re.compile(
            r'\bDeprecated compatibility option\b|\bcompatibility flag\b|\bcompatibility-only fallback\b',
            re.I,
        ),
    ),
    (
        'retired module-layout proof section marker',
        re.compile(r'^\s*#\s*(?:Compatibility Surface|Direct Delegations)\s*$'),
    ),
    (
        'retired optional pydantic compat import alias marker',
        _OPTIONAL_PYDANTIC_COMPAT_IMPORT_ALIAS_RE,
    ),
    (
        'retired python module command marker',
        _RETIRED_PYTHON_MODULE_COMMAND_RE,
    ),
    ('root-scripts fixture marker', re.compile(r"\btmp_path\s*/\s*['\"]scripts['\"]")),
)
_HUNK_NEW_LINE_RE = re.compile(r'\+(\d+)(?:,\d+)?')

# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
