"""Diff-coverage CLI.

Responsibility: check coverage on changed lines using one coverage JSON report.
Usage: invoke via `di-effect repo check quality diff-coverage`.
Boundary: CLI binding and diff/coverage evaluation only; policy defaults stay package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated

from attrs import frozen

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.git.commands.changes import resolve_diff_base
from di_effect_tooling.process.commands.execution.run import run_command as run_process_command
from di_effect_tooling.process.commands.results.access import EXTERNAL_TEXT_ERRORS
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.policy.checks.quality.diff_coverage import (
    DIFF_COVERAGE_DEFAULT_COVERAGE_JSON,
)
from di_effect_tooling.repo.policy.checks.quality.diff_coverage import (
    DIFF_COVERAGE_DEFAULT_FAIL_UNDER,
)
from di_effect_tooling.repo.policy.checks.quality.diff_coverage import DIFF_COVERAGE_DEFAULT_HEAD
from di_effect_tooling.repo.policy.checks.quality.diff_coverage import (
    DIFF_COVERAGE_DEFAULT_SHOW_MISSING,
)
from di_effect_tooling.repo.policy.checks.quality.diff_coverage import (
    DIFF_COVERAGE_IGNORED_PREFIXES,
)
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_EXPLICIT_OPTIONS = {
    'coverage_json': ('--coverage-json',),
    'base': ('--base',),
    'head': ('--head',),
    'fail_under': ('--fail-under',),
    'show_missing': ('--show-missing',),
}
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.quality.diff-coverage')

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check coverage on changed lines using one coverage JSON report.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    *,
    coverage_json: Annotated[
        str,
        cyclopts.Parameter(
            name='--coverage-json',
            help='Coverage JSON report path.',
            show_default=True,
        ),
    ] = DIFF_COVERAGE_DEFAULT_COVERAGE_JSON,
    base: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--base',
            help='Base git ref for diff.',
            show_default=False,
        ),
    ] = None,
    head: Annotated[
        str,
        cyclopts.Parameter(
            name='--head',
            help='Head git ref for diff.',
            show_default=True,
        ),
    ] = DIFF_COVERAGE_DEFAULT_HEAD,
    fail_under: Annotated[
        float,
        cyclopts.Parameter(
            name='--fail-under',
            help='Fail when coverage percentage is below this value.',
            show_default=True,
        ),
    ] = DIFF_COVERAGE_DEFAULT_FAIL_UNDER,
    show_missing: Annotated[
        bool,
        cyclopts.Parameter(
            name='--show-missing',
            negative=False,
            help='Show missing lines for changed files.',
            show_default=True,
        ),
    ] = DIFF_COVERAGE_DEFAULT_SHOW_MISSING,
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
    """Check diff coverage using a coverage JSON report."""
    return run(
        prepare_cyclopts_callback_args(
            locals(),
            explicit_options=_EXPLICIT_OPTIONS,
        )
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace) -> int:
    """Run the diff-coverage check from a prepared namespace."""
    return _run_diff_coverage_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _DiffCoverageDefaults:
    coverage_json: str = DIFF_COVERAGE_DEFAULT_COVERAGE_JSON
    base: str | None = None
    head: str = DIFF_COVERAGE_DEFAULT_HEAD
    fail_under: float = DIFF_COVERAGE_DEFAULT_FAIL_UNDER
    show_missing: bool = DIFF_COVERAGE_DEFAULT_SHOW_MISSING


def _resolve_base(root: Path, base: str | None) -> str:
    return resolve_diff_base(root, base, use_upstream=True)


def _git_diff(base: str, head: str) -> str:
    result = run_process_command(
        ['git', 'diff', '--unified=0', f'{base}...{head}'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
        errors=EXTERNAL_TEXT_ERRORS,
    )
    if command_exit_code(result) != 0:
        return ''
    return result.stdout


def _parse_hunks(diff_text: str) -> dict[str, set[int]]:
    changed: dict[str, set[int]] = {}
    current_file: str | None = None
    for line in diff_text.splitlines():
        if line.startswith('+++ '):
            path = line[4:].strip()
            if path.startswith('b/'):
                path = path[2:]
            current_file = None if path == '/dev/null' else path
            continue
        if line.startswith('@@') and current_file:
            header = line.split('@@')[1].strip()
            if ' +' not in header:
                continue
            new_part = header.split(' +', 1)[1]
            if ' ' in new_part:
                new_part = new_part.split(' ', 1)[0]
            if ',' in new_part:
                start_str, count_str = new_part.split(',', 1)
                start = int(start_str)
                count = int(count_str)
            else:
                start = int(new_part)
                count = 1
            if count == 0:
                continue
            lines = changed.setdefault(current_file, set())
            for offset in range(count):
                lines.add(start + offset)
    return changed


def _load_coverage(
    root: Path, coverage_json: Path
) -> tuple[dict[str, set[int]], dict[str, set[int]]]:
    if not coverage_json.exists():
        raise FileNotFoundError(str(coverage_json))
    payload = mapping_or_empty(load_json_mapping(coverage_json))
    raw_files = payload.get('files')
    if not isinstance(raw_files, Mapping):
        reason = f'coverage report "files" must be a JSON object: {coverage_json}'
        raise TypeError(reason)
    files = mapping_or_empty(raw_files)
    executed_map: dict[str, set[int]] = {}
    measured_map: dict[str, set[int]] = {}
    for path, raw_info in files.items():
        info = mapping_or_empty(raw_info)
        if not info:
            continue
        path_text = str(path)
        executed = _int_set(info.get('executed_lines'))
        missing = _int_set(info.get('missing_lines'))
        excluded = _int_set(info.get('excluded_lines'))
        measured = executed | missing | excluded
        executed_map[path_text] = executed
        measured_map[path_text] = measured
        if not Path(path_text).is_absolute():
            resolved = str((root / path_text).resolve())
            executed_map[resolved] = executed
            measured_map[resolved] = measured
    return executed_map, measured_map


def _normalize_path(root: Path, path: str) -> str:
    resolved = (root / path).resolve()
    return str(resolved)


def _summarize(
    changed: dict[str, set[int]],
    executed_map: dict[str, set[int]],
    measured_map: dict[str, set[int]],
    root: Path,
) -> tuple[int, int, list[str]]:
    ignored_prefixes = DIFF_COVERAGE_IGNORED_PREFIXES
    covered = 0
    total = 0
    missing_lines = []
    for rel_path, lines in changed.items():
        if not rel_path.endswith('.py'):
            continue
        normalized = normalize_slash_path(rel_path)
        if normalized.startswith(ignored_prefixes):
            continue
        abs_path = _normalize_path(root, rel_path)
        executed = executed_map.get(abs_path) or executed_map.get(rel_path)
        measured = measured_map.get(abs_path) or measured_map.get(rel_path)
        if executed is None:
            executed = set()
        if measured is None:
            relevant_lines = lines
        else:
            relevant_lines = {line_no for line_no in lines if line_no in measured}
        for line_no in relevant_lines:
            total += 1
            if line_no in executed:
                covered += 1
            else:
                missing_lines.append(f'{normalize_slash_path(rel_path)}:{line_no}')
    return covered, total, missing_lines


def _render_percentage(value: float) -> str:
    return f'{value:.2f}%'


def _run_diff_coverage_check(args: RuntimeNamespace) -> int:
    root = repo_root()
    base = _resolve_base(root, args.base)
    diff_text = _git_diff(base, args.head)
    changed = _parse_hunks(diff_text)
    if not changed:
        emit_check_skip('Diff coverage', reason='no changed lines detected')
        return 0
    coverage_path = Path(args.coverage_json)
    if not coverage_path.is_absolute():
        coverage_path = root / coverage_path
    try:
        executed_map, measured_map = _load_coverage(root, coverage_path)
    except FileNotFoundError:
        emit_check_error(
            'Diff coverage',
            reason=f'coverage report not found: {coverage_path}',
        )
        return 2
    except json.JSONDecodeError as exc:
        emit_check_error(
            'Diff coverage',
            reason=f'invalid coverage JSON: {coverage_path} ({exc.msg}: line {exc.lineno} column {exc.colno})',
        )
        return 2
    except (OSError, TypeError, ValueError) as exc:
        emit_check_error('Diff coverage', reason=str(exc))
        return 2
    covered, total, missing_lines = _summarize(changed, executed_map, measured_map, root)
    if total == 0:
        emit_check_skip('Diff coverage', reason='no executable Python lines changed')
        return 0
    percentage = (covered / total) * 100.0
    failed = percentage < args.fail_under
    return emit_issue_check_outcome(
        'Diff coverage',
        rows=[
            ('Coverage', _render_percentage(percentage)),
            ('Covered lines', covered),
            ('Changed lines', total),
            ('Threshold', _render_percentage(args.fail_under)),
            ('Missing lines', len(missing_lines)),
        ],
        issues=missing_lines if failed and args.show_missing else (),
        hint=(
            None
            if not failed or args.show_missing or not missing_lines
            else 'rerun with --show-missing to list uncovered changed lines'
        ),
        issue_title='Missing lines',
        success_detail=f'{_render_percentage(percentage)} ({covered}/{total} lines) against threshold {_render_percentage(args.fail_under)}',
        failed=failed,
    )


def _int_set(raw: object) -> set[int]:
    if not isinstance(raw, (list, tuple)):
        return set()
    values: set[int] = set()
    for item in raw:
        if isinstance(item, int):
            values.add(item)
    return values


# ============================================================================
# Module State
# ============================================================================

_DEFAULTS = _DiffCoverageDefaults()

# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
