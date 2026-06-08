"""OpenSpec live spec diff guard CLI.

Responsibility: block out-of-scope live spec changes, accidental scenario deletion, and changed
archive deltas whose requirement semantics no longer match live specs unless explicit evidence is
present.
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
from typing import Annotated

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report
from di_effect_tooling.cli.reporting.presentation import render_section
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.git.commands.files import git_diff_text
from di_effect_tooling.git.commands.files import git_show_text
from di_effect_tooling.git.commands.files import git_untracked_files
from di_effect_tooling.git.commands.refs import git_head_branch
from di_effect_tooling.git.commands.refs import resolve_upstream
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.checks.live_spec_diff'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_LIVE_SPEC_DIFF_REEXEC'
_REMOVED_SCENARIO_RE = re.compile(r'^-#### Scenario: (?P<title>.+?)\s*$')
_DIFF_SPEC_PATH_RE = re.compile(r'^\+\+\+ b/(?P<path>openspec/specs/[^/]+/spec\.md)$')
_EXPLICIT_REMOVAL_HEADING_RE = re.compile(r'^## (?:REMOVED|RENAMED) Requirements\s*$')
_SCENARIO_RENAME_FROM_RE = re.compile(r'^-\s+FROM Scenario:\s*(?P<title>.+?)\s*$')
_SCENARIO_RENAME_TO_RE = re.compile(r'^-\s+TO Scenario:\s*(?P<title>.+?)\s*$')
_DELTA_SECTION_BLOCK_RE = re.compile(
    r'(?ms)^##\s+'
    r'(?P<title>ADDED Requirements|MODIFIED Requirements|REMOVED Requirements|RENAMED Requirements)'
    r'\s*$(?P<body>.*?)(?=^##\s+|\Z)'
)
_REQUIREMENT_HEADING_RE = re.compile(
    r'^###\s+Requirement:[ \t]*(?P<title>.+?)[ \t]*$',
    flags=re.MULTILINE,
)
_REQUIREMENT_RENAME_TO_RE = re.compile(r'^-\s+TO:\s*(?P<title>.+?)\s*$')
_MARKDOWN_REFERENCE_DEFINITION_RE = re.compile(r'^\s*\[[^\]\n]+\]:\s*.*$')
_MARKDOWN_INLINE_LINK_RE = re.compile(r'(?<!!)\[(?P<label>[^\]\n]+)\]\([^\n)]*\)')
_MARKDOWN_REFERENCE_LINK_RE = re.compile(r'(?<!!)\[(?P<label>[^\]\n]+)\]\[[^\]\n]*\]')
_LIVE_SPEC_PATH_PARTS = 4
_MIN_CHANGE_DELTA_SPEC_PARTS = 6
_SPEC_FILENAME = 'spec.md'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.openspec.check.live-spec-diff')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Fail when live OpenSpec changes lack matching delta scope or removal/rename deltas.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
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
    """Run the live-spec diff guard."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run(
        attach_control_args(
            args,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
        )
    )


# ============================================================================
# Public API
# ============================================================================


def collect_live_spec_diff_issues(
    root: Path,
    *,
    diff_text: str | None = None,
    delta_texts: Sequence[str] | None = None,
    changed_paths: Sequence[str] | None = None,
    check_archive_delta_consistency: bool = True,
) -> tuple[str, ...]:
    """Return blocking live-spec diff issues for one checkout."""
    diff = _changed_live_spec_diff(root) if diff_text is None else str(diff_text)
    paths = _collection_changed_paths(root, diff_text=diff_text, changed_paths=changed_paths)
    removed = removed_scenario_rows(diff)
    deltas = _changed_delta_texts(root, paths=paths) if delta_texts is None else tuple(delta_texts)
    archive_delta_issues = (
        _changed_archive_delta_consistency_issues(root, paths)
        if check_archive_delta_consistency
        else ()
    )
    return (
        *_changed_live_spec_scope_issues(root, paths),
        *_removed_scenario_issues(removed, deltas),
        *archive_delta_issues,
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


def _collection_changed_paths(
    root: Path,
    *,
    diff_text: str | None,
    changed_paths: Sequence[str] | None,
) -> tuple[str, ...]:
    if changed_paths is not None:
        return tuple(changed_paths)
    if diff_text is not None:
        return ()
    return _changed_paths(root)


def _removed_scenario_issues(
    removed: Sequence[tuple[str, str]],
    deltas: Sequence[str],
) -> tuple[str, ...]:
    if not removed:
        return ()
    if _declares_explicit_removal_or_rename(deltas):
        return ()
    if _declares_scenario_rename_for_removed(removed, deltas):
        return ()
    return tuple(
        f'{path} removed `{scenario}` without `## REMOVED Requirements` or '
        '`## RENAMED Requirements` delta or `- FROM Scenario:` / `- TO Scenario:` rename markers'
        for path, scenario in removed
    )


def _run(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    reexec_exit_code = maybe_reexec_module_in_host_env(
        _MODULE_NAME,
        build_control_reexec_argv(cli_args),
        root=root,
        reexec_env=_REEXEC_ENV,
    )
    if reexec_exit_code is not None:
        return reexec_exit_code

    changed_paths = _changed_paths(root)
    check_archive_delta_consistency = _archive_delta_consistency_enabled(root)
    issues = collect_live_spec_diff_issues(
        root,
        changed_paths=changed_paths,
        check_archive_delta_consistency=check_archive_delta_consistency,
    )
    if issues:
        emit_report(_failure_report(issues), level='error')
        return 1
    archive_delta_paths = (
        _changed_archived_delta_spec_paths(changed_paths) if check_archive_delta_consistency else ()
    )
    if not _live_spec_paths(changed_paths) and not archive_delta_paths:
        emit_check_skip(
            'OpenSpec live spec diff',
            reason='no changed live spec files or archived delta specs',
        )
        return 0
    emit_check_success('OpenSpec live spec diff', detail='scope and scenario guard passed')
    return 0


def _failure_report(issues: Sequence[str]) -> str:
    return render_report(
        'OpenSpec live spec diff',
        [
            render_section(
                'Summary',
                rows=[
                    ('Status', 'failed'),
                    ('Issues', len(issues)),
                ],
            ),
            render_section('Issues', bullets=issues),
            render_section(
                'Remediation',
                bullets=[
                    'restore live spec edits that are unrelated to the archived or active change',
                    'or add a matching OpenSpec delta spec for each changed live spec capability',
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


def _changed_delta_texts(root: Path, *, paths: Sequence[str] | None = None) -> tuple[str, ...]:
    texts = []
    for path in paths or _changed_paths(root):
        if not _is_change_delta_spec_path(path):
            continue
        full_path = root / path
        if full_path.is_file():
            texts.append(read_text(full_path))
    return tuple(texts)


def _changed_archive_delta_consistency_issues(
    root: Path,
    changed_paths: Sequence[str],
) -> tuple[str, ...]:
    issues: list[str] = []
    for delta_path in _changed_archived_delta_spec_paths(changed_paths):
        full_delta_path = root / delta_path
        if not full_delta_path.is_file():
            continue
        capability = _change_delta_spec_capability(delta_path)
        live_path = f'openspec/specs/{capability}/spec.md'
        full_live_path = root / live_path
        if not full_live_path.is_file():
            issues.append(
                f'{delta_path} targets archived delta capability `{capability}` without live spec '
                f'`{live_path}`'
            )
            continue
        live_titles = frozenset(_requirement_titles(read_text(full_live_path)))
        issues.extend(
            _archived_delta_requirement_consistency_issues(
                delta_path,
                read_text(full_delta_path),
                live_path=live_path,
                live_titles=live_titles,
            )
        )
    return tuple(issues)


def _archived_delta_requirement_consistency_issues(
    delta_path: str,
    delta_text: str,
    *,
    live_path: str,
    live_titles: frozenset[str],
) -> tuple[str, ...]:
    issues: list[str] = []
    for section, body in _delta_section_blocks(delta_text):
        titles = _requirement_titles(body)
        if section in {'ADDED Requirements', 'MODIFIED Requirements'}:
            issues.extend(
                f'{delta_path} {section} requirement `{title}` is missing from live spec '
                f'`{live_path}`'
                for title in titles
                if title not in live_titles
            )
            continue
        if section == 'REMOVED Requirements':
            issues.extend(
                f'{delta_path} REMOVED Requirements requirement `{title}` still exists in live spec '
                f'`{live_path}`'
                for title in titles
                if title in live_titles
            )
            continue
        if section == 'RENAMED Requirements':
            issues.extend(
                f'{delta_path} RENAMED Requirements target `{target}` is missing from live spec '
                f'`{live_path}`'
                for target in _requirement_rename_targets(body)
                if target not in live_titles
            )
    return tuple(issues)


def _changed_paths(root: Path) -> tuple[str, ...]:
    rows: list[str] = []
    rows.extend(
        _git_diff_lines(
            root,
            ('--name-only', '--diff-filter=ACMRTD', *_base_range_args(root), '--'),
        )
    )
    rows.extend(_git_diff_lines(root, ('--cached', '--name-only', '--diff-filter=ACMRTD', '--')))
    rows.extend(_git_diff_lines(root, ('--name-only', '--diff-filter=ACMRTD', '--')))
    rows.extend(_untracked_change_markdown_paths(root))
    return tuple(_dedupe(rows))


def _changed_archived_delta_spec_paths(changed_paths: Sequence[str]) -> tuple[str, ...]:
    return tuple(
        path
        for path in changed_paths
        if path.startswith('openspec/changes/archive/') and _is_change_delta_spec_path(path)
    )


def _archive_delta_consistency_enabled(root: Path) -> bool:
    return (git_head_branch(root) or '').startswith('task/')


def _changed_live_spec_scope_issues(root: Path, changed_paths: Sequence[str]) -> tuple[str, ...]:
    delta_capabilities = _changed_delta_spec_capabilities(changed_paths)
    issues = []
    for path in _live_spec_paths(changed_paths):
        if _is_rendered_prose_equivalent_live_spec_change(root, path):
            continue
        capability = _spec_path_capability(path, prefix=('openspec', 'specs'))
        if capability and capability in delta_capabilities:
            continue
        issues.append(
            f'{path} changed without matching delta spec '
            f'`openspec/changes/*/specs/{capability or "<capability>"}/spec.md`'
        )
    return tuple(issues)


def _is_rendered_prose_equivalent_live_spec_change(root: Path, path: str) -> bool:
    """Return whether one live spec changed only Markdown link metadata or wrapping."""
    base_ref = _base_ref(root)
    if not base_ref:
        return False
    base_text = git_show_text(root, base_ref, path)
    current_path = root / path
    if base_text is None or not current_path.is_file():
        return False
    return _rendered_prose_signature(base_text) == _rendered_prose_signature(
        read_text(current_path)
    )


def _rendered_prose_signature(text: str) -> str:
    """Return a stable prose signature that ignores link destination metadata."""
    lines = []
    for line in str(text or '').splitlines():
        if _MARKDOWN_REFERENCE_DEFINITION_RE.match(line):
            continue
        without_inline_targets = _MARKDOWN_INLINE_LINK_RE.sub(r'\g<label>', line)
        without_reference_keys = _MARKDOWN_REFERENCE_LINK_RE.sub(
            r'\g<label>', without_inline_targets
        )
        lines.append(without_reference_keys)
    return re.sub(r'\s+', ' ', '\n'.join(lines)).strip()


def _changed_delta_spec_capabilities(changed_paths: Sequence[str]) -> frozenset[str]:
    return frozenset(
        capability
        for path in changed_paths
        for capability in (_change_delta_spec_capability(path),)
        if capability
    )


def _live_spec_paths(paths: Sequence[str]) -> tuple[str, ...]:
    return tuple(
        path for path in paths if path.startswith('openspec/specs/') and path.endswith('/spec.md')
    )


def _change_delta_spec_capability(path: str) -> str:
    parts = tuple(str(path or '').split('/'))
    if len(parts) < _MIN_CHANGE_DELTA_SPEC_PARTS or parts[0] != 'openspec' or parts[1] != 'changes':
        return ''
    try:
        specs_index = parts.index('specs')
    except ValueError:
        return ''
    if specs_index + 2 >= len(parts) or parts[-1] != _SPEC_FILENAME:
        return ''
    return parts[specs_index + 1].strip()


def _spec_path_capability(path: str, *, prefix: tuple[str, str]) -> str:
    parts = tuple(str(path or '').split('/'))
    if len(parts) != _LIVE_SPEC_PATH_PARTS or parts[:2] != prefix or parts[-1] != _SPEC_FILENAME:
        return ''
    return parts[2].strip()


def _delta_section_blocks(text: str) -> tuple[tuple[str, str], ...]:
    return tuple(
        (match.group('title').strip(), match.group('body'))
        for match in _DELTA_SECTION_BLOCK_RE.finditer(str(text or ''))
    )


def _requirement_titles(text: str) -> tuple[str, ...]:
    return tuple(
        match.group('title').strip()
        for match in _REQUIREMENT_HEADING_RE.finditer(str(text or ''))
        if match.group('title').strip()
    )


def _requirement_rename_targets(text: str) -> tuple[str, ...]:
    return tuple(
        match.group('title').strip()
        for line in str(text or '').splitlines()
        for match in (_REQUIREMENT_RENAME_TO_RE.match(line.strip()),)
        if match is not None and match.group('title').strip()
    )


def _base_range_args(root: Path) -> tuple[str, ...]:
    base = _base_ref(root)
    return (f'{base}...HEAD',) if base else ()


def _base_ref(root: Path) -> str:
    branch = git_head_branch(root) or ''
    if branch == 'dev':
        return ''
    upstream = resolve_upstream(root)
    return upstream or ('dev' if branch.startswith('task/') else '')


def _declares_explicit_removal_or_rename(texts: Iterable[str]) -> bool:
    return any(
        _EXPLICIT_REMOVAL_HEADING_RE.match(line.strip())
        for text in texts
        for line in text.splitlines()
    )


def _declares_scenario_rename_for_removed(
    removed: Sequence[tuple[str, str]],
    texts: Iterable[str],
) -> bool:
    renamed_from: set[str] = set()
    has_rename_target = False
    for text in texts:
        for line in text.splitlines():
            from_match = _SCENARIO_RENAME_FROM_RE.match(line.strip())
            if from_match is not None:
                renamed_from.add(from_match.group('title').strip())
                continue
            to_match = _SCENARIO_RENAME_TO_RE.match(line.strip())
            if to_match is not None and to_match.group('title').strip():
                has_rename_target = True
    if not has_rename_target:
        return False
    return all(scenario in renamed_from for _path, scenario in removed)


def _is_change_delta_spec_path(path: str) -> bool:
    return bool(_change_delta_spec_capability(path))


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

main = cyclopts_app_main(app)
