"""Exception-budget growth check.

Responsibility: block unreviewed additions to baseline, allowlist, and exemption policy files.
Usage: invoke through ``di-effect repo check governance exception-budget`` with a diff base/head.
Boundary: diff-level exception growth only; individual policy semantics stay with their owners.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated
from typing import cast

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.process.commands.execution.run import run_command as execute_process_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_output
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Exception budget'
DEFAULT_POLICY_PATH = Path('.config/tooling/repo/exception_budget.toml')
ALLOW_ENV = 'DI_EFFECT_ALLOW_EXCEPTION_BUDGET_INCREASE'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.governance.exception-budget')
_EXPLICIT_OPTIONS = {
    'policy': ('--policy',),
    'base': ('--base',),
    'head': ('--head',),
    'allow_increase': ('--allow-increase',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check exception-budget additions in policy diffs.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    *,
    policy: Annotated[
        str,
        cyclopts.Parameter(
            name='--policy',
            help='Exception-budget policy path.',
            show_default=False,
        ),
    ] = str(DEFAULT_POLICY_PATH),
    base: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--base',
            help='Base git ref for diff scans.',
            show_default=False,
        ),
    ] = None,
    head: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--head',
            help='Head git ref for diff scans.',
            show_default=False,
        ),
    ] = None,
    allow_increase: Annotated[
        bool,
        cyclopts.Parameter(
            name='--allow-increase',
            negative=False,
            help='Allow new exception-budget entries.',
            show_default=False,
        ),
    ] = False,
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
            help='Config section path (TOML tables; JSON key path only for compatibility).',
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
    """Run the exception-budget growth check."""
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    return run(args)


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the exception-budget growth check from a prepared namespace."""
    return _run_exception_budget_check(require_runtime_namespace(args))


# ============================================================================
# Private Helpers
# ============================================================================


def _run_exception_budget_check(args: RuntimeNamespace) -> int:
    if namespace_bool(args, 'allow_increase') or _env_allows_growth(os.environ):
        emit_check_skip(CHECK_TITLE, reason='exception-budget increase explicitly allowed')
        return 0
    root = repo_root()
    base = namespace_optional_str(args, 'base') or ''
    head = namespace_optional_str(args, 'head') or ''
    policy_path = _resolve_policy_path(
        root,
        namespace_str(args, 'policy', str(DEFAULT_POLICY_PATH)),
    )
    try:
        policy = load_toml_mapping(policy_path, encoding='utf-8')
    except (OSError, TypeError, ValueError) as exc:
        return emit_issue_check_outcome(CHECK_TITLE, issues=[str(exc)])
    protected_patterns = _protected_patterns(policy)
    if not protected_patterns:
        return emit_issue_check_outcome(
            CHECK_TITLE,
            issues=[
                'rules.protected_path_patterns must contain at least one protected path pattern'
            ],
        )
    additions = (
        _collect_exception_budget_additions(
            root,
            protected_patterns=protected_patterns,
            base=base,
            head=head,
        )
        if base
        else _collect_worktree_exception_budget_additions(
            root,
            protected_patterns=protected_patterns,
        )
    )
    return emit_issue_check_outcome(
        CHECK_TITLE,
        issues=[
            f'{path}:{line_no}: new exception-budget line requires explicit approval: {text}'
            for path, line_no, text in additions
        ],
        hint=f'Set {ALLOW_ENV}=1 or pass --allow-increase only with explicit review.',
    )


def _env_allows_growth(env: Mapping[str, str]) -> bool:
    return str(env.get(ALLOW_ENV, '')).strip().lower() in {'1', 'true', 'yes', 'on'}


def _resolve_policy_path(root: Path, raw_path: str) -> Path:
    path = Path(str(raw_path or DEFAULT_POLICY_PATH)).expanduser()
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _protected_patterns(policy: Mapping[str, object]) -> tuple[str, ...]:
    rules = policy.get('rules')
    if not isinstance(rules, MappingABC):
        return ()
    rules_mapping = cast(Mapping[str, object], rules)
    raw = rules_mapping.get('protected_path_patterns')
    if not isinstance(raw, list):
        return ()
    patterns = []
    for item in raw:
        token = str(item or '').strip()
        if token and token not in patterns:
            patterns.append(token)
    return tuple(patterns)


def _collect_exception_budget_additions(
    root: Path,
    *,
    protected_patterns: Sequence[str],
    base: str,
    head: str,
) -> list[tuple[str, int, str]]:
    if not protected_patterns:
        return []
    diff_args = ['git', 'diff', '--unified=0', '--no-ext-diff', base]
    if head:
        diff_args.append(head)
    diff_args.extend(_git_pathspec_args(protected_patterns))
    return _collect_diff_additions(root, diff_args, protected_patterns=protected_patterns)


def _collect_worktree_exception_budget_additions(
    root: Path,
    *,
    protected_patterns: Sequence[str],
) -> list[tuple[str, int, str]]:
    if not protected_patterns:
        return []
    additions = []
    additions.extend(
        _collect_diff_additions(
            root,
            [
                'git',
                'diff',
                '--unified=0',
                '--no-ext-diff',
                '--cached',
                *_git_pathspec_args(protected_patterns),
            ],
            protected_patterns=protected_patterns,
        )
    )
    additions.extend(
        _collect_diff_additions(
            root,
            [
                'git',
                'diff',
                '--unified=0',
                '--no-ext-diff',
                *_git_pathspec_args(protected_patterns),
            ],
            protected_patterns=protected_patterns,
        )
    )
    additions.extend(
        _collect_untracked_budget_lines(
            root,
            protected_patterns=protected_patterns,
        )
    )
    return _dedupe_additions(additions)


def _collect_diff_additions(
    root: Path,
    diff_args: Sequence[str],
    *,
    protected_patterns: Sequence[str],
) -> list[tuple[str, int, str]]:
    result = execute_process_command(
        list(diff_args),
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )
    if command_exit_code(result) not in (0, 1):
        message = (result.stderr or result.stdout or 'git diff failed').strip()
        return [('git diff', 0, message)]
    return _parse_added_lines(result.stdout, protected_patterns=protected_patterns)


def _git_pathspec_args(protected_patterns: Sequence[str]) -> tuple[str, ...]:
    pathspecs = []
    for pattern in protected_patterns:
        token = str(pattern or '').strip().lstrip('/')
        if token:
            pathspecs.append(f':(top,glob){token}')
    if not pathspecs:
        return ()
    return ('--', *tuple(pathspecs))


def _collect_untracked_budget_lines(
    root: Path,
    *,
    protected_patterns: Sequence[str],
) -> list[tuple[str, int, str]]:
    result = execute_process_command(
        [
            'git',
            'ls-files',
            '--others',
            '--exclude-standard',
            *_git_pathspec_args(protected_patterns),
        ],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )
    if command_exit_code(result) != 0:
        message = (result.stderr or result.stdout or 'git ls-files failed').strip()
        return [('git ls-files', 0, message)]
    additions = []
    for raw_path in command_output(result).splitlines():
        path = raw_path.strip()
        if not path or not matches_any_path_glob(path, protected_patterns):
            continue
        additions.extend(_collect_budget_file_lines(root, path))
    return additions


def _collect_budget_file_lines(root: Path, path: str) -> list[tuple[str, int, str]]:
    full_path = root / path
    if not full_path.is_file():
        return []
    try:
        lines = read_lines(full_path, encoding='utf-8')
    except OSError as exc:
        return [(path, 0, str(exc))]
    additions = []
    for line_no, line in enumerate(lines, start=1):
        text = line.strip()
        if _is_budget_line(text):
            additions.append((path, line_no, text))
    return additions


def _dedupe_additions(
    additions: Sequence[tuple[str, int, str]],
) -> list[tuple[str, int, str]]:
    seen = set()
    deduped = []
    for item in additions:
        if item in seen:
            continue
        seen.add(item)
        deduped.append(item)
    return deduped


def _parse_added_lines(
    diff_text: str,
    *,
    protected_patterns: Sequence[str],
) -> list[tuple[str, int, str]]:
    additions = []
    current_path = ''
    new_line = 0
    for line in diff_text.splitlines():
        if line.startswith('+++ b/'):
            current_path = line.removeprefix('+++ b/')
            new_line = 0
            continue
        if line.startswith('@@ '):
            new_line = _parse_hunk_new_start(line)
            continue
        if not current_path or not matches_any_path_glob(current_path, protected_patterns):
            continue
        if line.startswith('+') and not line.startswith('+++'):
            text = line[1:].strip()
            if _is_budget_line(text):
                additions.append((current_path, new_line, text))
            new_line += 1
            continue
        if line.startswith('-') and not line.startswith('---'):
            continue
        if new_line:
            new_line += 1
    return additions


def _parse_hunk_new_start(line: str) -> int:
    try:
        new_part = line.split(' +', 1)[1].split(' ', 1)[0]
        return int(new_part.split(',', 1)[0])
    except (IndexError, TypeError, ValueError):
        return 0


def _is_budget_line(text: str) -> bool:
    if not text or text.startswith('#'):
        return False
    return text not in {'[meta]', '[scan]', '[rules]'}


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
