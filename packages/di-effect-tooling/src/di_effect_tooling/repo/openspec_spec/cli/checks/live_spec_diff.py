"""OpenSpec live spec diff guard CLI.

Responsibility: block accidental live spec scenario deletion unless an explicit removal or rename
delta is present.
Usage: invoke via ``di-effect repo openspec check live-spec-diff`` or promotion-readiness.
Boundary: repo-local validation only; no official OpenSpec lifecycle mutation or spec application.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report
from di_effect_tooling.cli.reporting.presentation import render_section
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.git.commands.files import git_diff_text
from di_effect_tooling.git.commands.files import git_untracked_files
from di_effect_tooling.git.commands.refs import git_head_branch
from di_effect_tooling.git.commands.refs import resolve_upstream
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.checks.live_spec_diff'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_LIVE_SPEC_DIFF_REEXEC'
_REMOVED_SCENARIO_RE = re.compile(r'^-#### Scenario: (?P<title>.+?)\s*$')
_DIFF_SPEC_PATH_RE = re.compile(r'^\+\+\+ b/(?P<path>openspec/specs/[^/]+/spec\.md)$')
_EXPLICIT_REMOVAL_HEADING_RE = re.compile(r'^## (?:REMOVED|RENAMED) Requirements\s*$')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Fail when live OpenSpec scenarios are removed without explicit removal or rename deltas.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the live-spec diff guard."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
        post_prepare=lambda args: attach_control_args(
            args,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
        ),
    )


# ============================================================================
# Public API
# ============================================================================


def collect_live_spec_diff_issues(
    root: Path,
    *,
    diff_text: str | None = None,
    delta_texts: Sequence[str] | None = None,
) -> tuple[str, ...]:
    """Return blocking live-spec diff issues for one checkout."""
    diff = _changed_live_spec_diff(root) if diff_text is None else str(diff_text)
    removed = removed_scenario_rows(diff)
    if not removed:
        return ()
    deltas = _changed_delta_texts(root) if delta_texts is None else tuple(delta_texts)
    if _declares_explicit_removal_or_rename(deltas):
        return ()
    return tuple(
        f'{path} removed `{scenario}` without `## REMOVED Requirements` or '
        '`## RENAMED Requirements` delta'
        for path, scenario in removed
    )


def removed_scenario_rows(diff_text: str) -> tuple[tuple[str, str], ...]:
    """Return removed live spec scenario headings from a unified diff."""
    rows: list[tuple[str, str]] = []
    current_path = ''
    for line in str(diff_text or '').splitlines():
        path_match = _DIFF_SPEC_PATH_RE.match(line)
        if path_match:
            current_path = path_match.group('path')
            continue
        scenario_match = _REMOVED_SCENARIO_RE.match(line)
        if scenario_match and current_path:
            rows.append((current_path, scenario_match.group('title').strip()))
    return tuple(rows)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object) -> int:
    root = repo_root()
    reexec_exit_code = maybe_reexec_module_in_host_env(
        _MODULE_NAME,
        build_control_reexec_argv(args),
        root=root,
        reexec_env=_REEXEC_ENV,
    )
    if reexec_exit_code is not None:
        return reexec_exit_code

    issues = collect_live_spec_diff_issues(root)
    if not _changed_live_spec_paths(root):
        emit_check_skip('OpenSpec live spec diff', reason='no changed live spec files')
        return 0
    if issues:
        emit_report(_failure_report(issues), level='error')
        return 1
    emit_check_success('OpenSpec live spec diff', detail='scenario retention guard passed')
    return 0


def _failure_report(issues: Sequence[str]) -> str:
    return render_report(
        'OpenSpec live spec diff',
        [
            render_section(
                'Summary',
                rows=[
                    ('Status', 'failed'),
                    ('Removed scenarios', len(issues)),
                ],
            ),
            render_section('Issues', bullets=issues),
            render_section(
                'Remediation',
                bullets=[
                    'restore accidentally removed scenarios',
                    'or add an explicit OpenSpec `## REMOVED Requirements` or `## RENAMED Requirements` delta',
                ],
            ),
        ],
    )


def _changed_live_spec_diff(root: Path) -> str:
    return '\n'.join(
        row
        for row in (
            _git_diff_text(
                root,
                ('--unified=0', *_base_range_args(root), '--', 'openspec/specs'),
            ),
            _git_diff_text(root, ('--cached', '--unified=0', '--', 'openspec/specs')),
            _git_diff_text(root, ('--unified=0', '--', 'openspec/specs')),
        )
        if row.strip()
    )


def _changed_live_spec_paths(root: Path) -> tuple[str, ...]:
    rows = _changed_paths(root)
    return tuple(
        path for path in rows if path.startswith('openspec/specs/') and path.endswith('/spec.md')
    )


def _changed_delta_texts(root: Path) -> tuple[str, ...]:
    texts = []
    for path in _changed_paths(root):
        if not _is_change_delta_spec_path(path):
            continue
        full_path = root / path
        if full_path.is_file():
            texts.append(read_text(full_path))
    return tuple(texts)


def _changed_paths(root: Path) -> tuple[str, ...]:
    rows: list[str] = []
    rows.extend(
        _git_diff_lines(
            root,
            ('--name-only', '--diff-filter=ACMRT', *_base_range_args(root), '--'),
        )
    )
    rows.extend(_git_diff_lines(root, ('--cached', '--name-only', '--diff-filter=ACMRT', '--')))
    rows.extend(_git_diff_lines(root, ('--name-only', '--diff-filter=ACMRT', '--')))
    rows.extend(_untracked_change_markdown_paths(root))
    return tuple(_dedupe(rows))


def _base_range_args(root: Path) -> tuple[str, ...]:
    branch = git_head_branch(root) or ''
    upstream = resolve_upstream(root)
    base = upstream or ('dev' if branch.startswith('task/') else '')
    return (f'{base}...HEAD',) if base else ()


def _declares_explicit_removal_or_rename(texts: Iterable[str]) -> bool:
    return any(
        _EXPLICIT_REMOVAL_HEADING_RE.match(line.strip())
        for text in texts
        for line in text.splitlines()
    )


def _is_change_delta_spec_path(path: str) -> bool:
    return path.startswith('openspec/changes/') and '/specs/' in path and path.endswith('/spec.md')


def _git_diff_lines(root: Path, args: Sequence[str]) -> tuple[str, ...]:
    return tuple(line.strip() for line in _git_diff_text(root, args).splitlines() if line.strip())


def _git_diff_text(root: Path, args: Sequence[str]) -> str:
    return git_diff_text(root, args) or ''


def _untracked_change_markdown_paths(root: Path) -> tuple[str, ...]:
    paths = git_untracked_files(root, ('openspec/changes',), suffixes=('.md',)) or []
    return tuple(path.relative_to(root).as_posix() for path in paths)


def _dedupe(values: Iterable[str]) -> tuple[str, ...]:
    rows = []
    seen = set()
    for value in values:
        token = str(value or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        rows.append(token)
    return tuple(rows)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
