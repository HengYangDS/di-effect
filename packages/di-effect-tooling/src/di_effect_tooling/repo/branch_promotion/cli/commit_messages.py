"""Validate commit subjects against Conventional Commit rules.

Responsibility: enforce Conventional Commit subject formatting in CI.
Usage: run via `di-effect repo branch commit-messages` or as an ad-hoc git validation command.
Boundary: reads git history and env vars; does not modify repo state.
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import os
import re
from collections.abc import Mapping
from pathlib import Path
from re import Pattern
from typing import Annotated

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.policy.checks.governance.commit_messages import COMMIT_SUBJECT_MAX
from di_effect_tooling.repo.policy.checks.governance.commit_messages import COMMIT_TYPES
from di_effect_tooling.repo.policy.checks.governance.commit_messages import MR_TITLE_DRAFT_PREFIXES
from di_effect_tooling.repo.policy.checks.governance.commit_messages import PROJECT_OVERRIDE_FILE
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

PUBLIC_COMMAND = build_command_plane_tool_text('repo.branch.commit-messages')
_EXPLICIT_OPTIONS = {
    'range_value': ('--range',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Validate commit subjects against Conventional Commit rules.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    range_value: Annotated[
        str,
        cyclopts.Parameter(
            name='--range',
            help='Git rev range override (default: auto).',
            show_default=False,
        ),
    ] = '',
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
    """Validate commit subjects against Conventional Commit rules."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_commit_message_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_commit_message_check(args: object) -> int:
    return _run(str(getattr(args, 'range_value', '') or ''))


def _repo_root() -> Path:
    result = run_command(['git', 'rev-parse', '--show-toplevel'], capture_output=True)
    if command_exit_code(result) == 0:
        return Path(result.stdout.strip())
    return repo_root()


def _load_config(root: Path) -> tuple[list[str], int]:
    types = list(COMMIT_TYPES)
    subject_max = COMMIT_SUBJECT_MAX
    config_path = root / PROJECT_OVERRIDE_FILE
    if not config_path.is_file():
        return types, subject_max
    try:
        data = load_toml_mapping(config_path, encoding='utf-8')
    except (OSError, TypeError, ValueError):
        return types, subject_max
    raw_types = data.get('commit_types')
    if isinstance(raw_types, list):
        normalized = [str(item).strip().lower() for item in raw_types if str(item).strip()]
        if normalized:
            types = normalized
    raw_max = data.get('commit_subject_max')
    if isinstance(raw_max, int):
        subject_max = raw_max
    else:
        with contextlib.suppress(TypeError, ValueError):
            raw_max_text = str(raw_max or '').strip()
            if raw_max_text:
                subject_max = int(raw_max_text)
    return types, subject_max


def _build_regex(types: list[str]) -> Pattern:
    types_pattern = '|'.join(re.escape(item) for item in types)
    scope = r'(?:\([A-Za-z0-9][A-Za-z0-9._/-]*\))?'
    bang = r'!?'
    task = r'(?:[A-Za-z0-9][A-Za-z0-9_-]*\s+\|\s+)?'
    return re.compile(rf'^(?:{types_pattern}){scope}{bang}:\s+{task}.+$')


def _is_zero_sha(value: str) -> bool:
    return bool(value) and set(value) == {'0'}


def _resolve_range(range_value: str, env: Mapping[str, str]) -> str:
    if range_value:
        return range_value
    target = env.get('CI_MERGE_REQUEST_TARGET_BRANCH_SHA')
    source = env.get('CI_MERGE_REQUEST_SOURCE_BRANCH_SHA')
    if target and source:
        return f'{target}..{source}'
    before = env.get('CI_COMMIT_BEFORE_SHA')
    after = env.get('CI_COMMIT_SHA')
    if before and after and not _is_zero_sha(before):
        return f'{before}..{after}'
    if after:
        return after
    return 'HEAD'


def _resolve_local_range(root: Path) -> str:
    result = run_command(
        ['git', 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{upstream}'],
        cwd=root,
        capture_output=True,
    )
    if command_exit_code(result) != 0:
        return ''
    upstream = result.stdout.strip()
    if not upstream:
        return ''
    return f'{upstream}..HEAD'


def _collect_subjects(root: Path, rev_range: str, *, max_count: int = 0) -> list[tuple[str, str]]:
    command = ['git', 'log', '--format=%H%x00%s']
    if max_count:
        command.append(f'--max-count={max_count}')
    command.append(rev_range)
    result = run_command(command, cwd=root, capture_output=True)
    if command_exit_code(result) != 0:
        message = result.stderr.strip() or 'Failed to read git history.'
        raise RuntimeError(message)
    subjects = []
    for line in result.stdout.splitlines():
        if not line:
            continue
        if '\x00' not in line:
            continue
        sha, subject = line.split('\x00', 1)
        subjects.append((sha.strip(), subject.strip()))
    return subjects


def _should_skip(subject: str) -> bool:
    return subject.startswith(('Merge ', 'Revert "', 'fixup! ', 'squash! '))


def _normalize_mr_title(title: str) -> str:
    title = title.strip()
    if not title:
        return ''
    prefixes = tuple(prefix.lower() for prefix in MR_TITLE_DRAFT_PREFIXES)
    lower = title.lower()
    for prefix in prefixes:
        if lower.startswith(prefix):
            return title[len(prefix) :].strip()
    return title


def _validate_subject(subject: str, pattern: Pattern, subject_max: int) -> str | None:
    if not subject or _should_skip(subject):
        return None
    if subject_max and len(subject) > subject_max:
        return f'subject too long ({len(subject)} > {subject_max})'
    if not pattern.match(subject):
        return 'invalid format'
    return None


def _run(range_value: str) -> int:
    root = _repo_root()
    types, subject_max = _load_config(root)
    pattern = _build_regex(types)
    env = os.environ
    is_ci = bool(env.get('CI') or env.get('CI_PIPELINE_SOURCE'))
    max_count = 0
    if range_value:
        rev_range = range_value
    elif is_ci:
        rev_range = _resolve_range('', env)
    else:
        rev_range = _resolve_local_range(root) or 'HEAD'
        if rev_range == 'HEAD':
            max_count = 1
    try:
        subjects = _collect_subjects(root, rev_range, max_count=max_count)
    except RuntimeError as exc:
        emit_check_error('Commit subjects', reason=str(exc))
        return 2
    mr_title = _normalize_mr_title(env.get('CI_MERGE_REQUEST_TITLE', ''))
    errors: list[str] = []
    for sha, subject in subjects:
        reason = _validate_subject(subject, pattern, subject_max)
        if reason:
            errors.append(f'{sha[:12]}: {subject} ({reason})')
    if mr_title:
        reason = _validate_subject(mr_title, pattern, subject_max)
        if reason:
            errors.append(f'MR title: {mr_title} ({reason})')
    return emit_issue_check_outcome(
        'Commit subjects',
        rows=[
            ('Range', rev_range),
            ('Allowed types', ', '.join(types)),
            ('Subject max', subject_max),
            ('Invalid subjects', len(errors)),
        ],
        issues=errors,
        hint='examples: feat(scope): task_id | summary; fix: summary',
        issue_title='Invalid commits',
        success_detail=f'validated {len(subjects) + (1 if mr_title else 0)} commit subject(s)',
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
