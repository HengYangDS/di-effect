"""Package-owned CLI surface for pydoclint.

Responsibility: expose the canonical pydoclint CLI and execute scoped runs.
Usage: invoke via `di-effect repo check quality pydoclint`.
Boundary: CLI binding, command execution, and scoped cache logic only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import sys
from collections.abc import Mapping
from collections.abc import Sequence
from functools import partial
from pathlib import Path
from re import Pattern
from time import perf_counter
from typing import Annotated

import di_effect_tooling.repo.python.targets as python_targets
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.runtime.parallel import available_cpu_count
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import run_cyclopts_prepared_command
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_DOCSTRING_TARGET_DIRS
from di_effect_tooling.process.commands.execution.run import run_command as run_process_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.modules import require_module
from di_effect_tooling.python.pydoclint.runner import install_docstring_parser_pydoclint_compat
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.python.target_files import merge_scoped_target_paths
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.workflow.caching.scoped_batch_cache import ScopedBatchCacheSpec
from di_effect_tooling.workflow.caching.scoped_batch_cache import compute_file_fingerprint
from di_effect_tooling.workflow.caching.scoped_batch_cache import run_scoped_batch_cache_if_possible
from di_effect_tooling.workflow.execution.support.parallel import map_ordered_tasks

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_PYDOCLINT_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PYDOCLINT_CACHE_PATH'
WORKERS_ENV = 'DI_EFFECT_PYDOCLINT_WORKERS'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/quality/pydoclint.json')
_CONFIG_PATH = Path('pyproject.toml')
_PYDOCLINT_RUNNER_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/python/pydoclint/runner.py'
)
_SCOPED_CACHE = ScopedBatchCacheSpec(
    CACHE_ENV,
    CACHE_PATH_ENV,
    DEFAULT_CACHE_PATH,
    CACHE_VERSION,
    frozenset(python_targets.PYTHON_CACHEABLE_TARGET_SUFFIXES),
)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.quality.pydoclint')
_EXPLICIT_OPTIONS = {
    'explain_policy': ('--explain-policy',),
    'targets_file': ('--targets-file',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Run pydoclint with repo defaults.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    *paths: Annotated[
        Path,
        cyclopts.Parameter(
            name='PATHS',
            help='Files or directories to lint (defaults to changed Python files in docstring scope).',
        ),
    ],
    targets_file: Annotated[
        Path | None,
        cyclopts.Parameter(
            name='--targets-file',
            help='File containing newline-delimited target paths.',
            show_default=False,
        ),
    ] = None,
    explain_policy: Annotated[
        bool,
        cyclopts.Parameter(
            name='--explain-policy',
            negative=False,
            help='Print the repository docstring policy and exit without running pydoclint.',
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
    """Run pydoclint with repo defaults."""
    return run_cyclopts_prepared_command(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
        runner=run,
        post_prepare=partial(
            apply_scoped_target_paths,
            merge_target_paths=merge_scoped_target_paths,
        ),
        ignore=('paths',),
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Execute one prepared pydoclint payload."""
    root = repo_root()
    if bool(getattr(args, 'explain_policy', False)):
        return _emit_policy_explanation(root)
    if not require_module(
        'pydoclint',
        install_hint='pydoclint not installed; install dev requirements to enable',
    ):
        return 1
    install_docstring_parser_pydoclint_compat()
    targets = _resolve_targets(root, list(getattr(args, 'paths', None) or []))
    if not targets:
        emit_line('No Python files to lint.')
        return 0
    target_error = _target_validation_error(root, targets)
    if target_error:
        emit_check_error('Pydoclint', reason=target_error)
        return 2
    cached_code = _run_with_cache_if_possible(root, targets)
    if cached_code is not None:
        return cached_code
    return _run_pydoclint_targets(root, targets)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_default_targets(root: Path) -> list[str]:
    return python_targets.resolve_changed_python_targets(
        root,
        roots=PYTHON_QUALITY_DOCSTRING_TARGET_DIRS,
        fallback=PYTHON_QUALITY_DOCSTRING_TARGET_DIRS,
    )


def _resolve_targets(root: Path, paths: list[Path]) -> list[str]:
    explicit_paths = list(paths or [])
    if explicit_paths:
        return python_targets.resolve_python_targets(root, explicit_paths, expand_directories=True)
    return python_targets.resolve_python_targets(
        root,
        [Path(target) for target in _resolve_default_targets(root)],
        expand_directories=True,
    )


def _target_validation_error(root: Path, targets: list[str]) -> str:
    invalid_targets = _targets_outside_docstring_scope(root, targets)
    if invalid_targets:
        return (
            'pydoclint targets outside configured docstring scope '
            '(python_quality.docstring_target_dirs): {}'.format(', '.join(invalid_targets))
        )
    exclude_pattern, exclude_error = _pydoclint_exclude_pattern(root)
    if exclude_error:
        return exclude_error
    masked_targets = _targets_masked_by_exclude(root, targets, exclude_pattern)
    if not masked_targets:
        return ''
    return 'pyproject.toml tool.pydoclint.exclude masks selected target(s): {}'.format(
        ', '.join(masked_targets)
    )


def _emit_policy_explanation(root: Path) -> int:
    config = _pydoclint_config_mapping(root)
    exclude = config.get('exclude', '<unset>')
    short_docstrings = config.get('skip-checking-short-docstrings', '<unset>')
    emit_line('Pydoclint policy')
    emit_line('Command: di-effect repo check quality pydoclint')
    emit_line(
        'Signature scope (python_quality.docstring_target_dirs): '
        + _format_targets(PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
    )
    emit_line(
        'Coverage scope (python_quality.docstring_coverage_target_dirs): '
        + _format_targets(PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS)
    )
    emit_line(f'Config: {_CONFIG_PATH.as_posix()} [tool.pydoclint]')
    emit_line(f'Exclude regex: {exclude}')
    emit_line(f'Short-docstring mode: skip-checking-short-docstrings={short_docstrings}')
    emit_line('Rule: concise single-sentence docstrings are valid when they only name intent.')
    emit_line(
        'Rule: structured Google docstrings are contracts; Args/Returns/Yields/Raises '
        'must match the implementation signature and behavior.'
    )
    emit_line(
        'Rule: pydoclint checks docstring signature/style consistency; docstr-coverage '
        'separately measures public API coverage on the coverage scope.'
    )
    emit_line(
        'Guard: selected targets outside docstring scope or masked by tool.pydoclint.exclude '
        'fail before pydoclint runs.'
    )
    return 0


def _format_targets(targets: Sequence[str]) -> str:
    return ', '.join(targets) if targets else '<empty>'


def _targets_masked_by_exclude(
    root: Path,
    targets: list[str],
    exclude_pattern: Pattern[str] | None,
) -> list[str]:
    if exclude_pattern is None:
        return []
    return [
        normalized
        for normalized in [_normalize_target(root, target) for target in targets]
        if exclude_pattern.search(normalized)
    ]


def _targets_outside_docstring_scope(root: Path, targets: list[str]) -> list[str]:
    return [
        normalized
        for normalized in [_normalize_target(root, target) for target in targets]
        if not _target_in_docstring_scope(normalized)
    ]


def _target_in_docstring_scope(target: str) -> bool:
    return any(
        target == scope or target.startswith(scope.rstrip('/') + '/')
        for scope in PYTHON_QUALITY_DOCSTRING_TARGET_DIRS
    )


def _normalize_target(root: Path, target: str) -> str:
    candidate = Path(target)
    if candidate.is_absolute():
        try:
            candidate = candidate.resolve().relative_to(root.resolve())
        except (OSError, RuntimeError, ValueError):
            return candidate.as_posix()
    normalized = candidate.as_posix()
    while normalized.startswith('./'):
        normalized = normalized[2:]
    return normalized


def _pydoclint_exclude_pattern(root: Path) -> tuple[Pattern[str] | None, str]:
    exclude = _pydoclint_config_mapping(root).get('exclude')
    if not isinstance(exclude, str) or not exclude.strip():
        return None, ''
    try:
        return re.compile(exclude), ''
    except re.error as exc:
        return None, f'invalid tool.pydoclint.exclude regex in pyproject.toml: {exc}'


def _pydoclint_config_mapping(root: Path) -> Mapping[str, object]:
    config_path = root / _CONFIG_PATH
    if not config_path.is_file():
        return {}
    payload = load_toml_mapping(config_path, encoding='utf-8')
    tool_mapping = mapping_or_empty(payload.get('tool'))
    if not tool_mapping:
        return {}
    return mapping_or_empty(tool_mapping.get('pydoclint'))


def _run_pydoclint_targets(root: Path, targets: list[str]) -> int:
    existing_targets = python_targets.resolve_python_targets(
        root,
        [Path(target) for target in targets],
        expand_directories=True,
    )
    if not existing_targets:
        emit_line('No Python files to lint.')
        return 0
    return _run_pydoclint_batches(root, _target_batches(existing_targets))


def _target_batches(targets: Sequence[str]) -> list[list[str]]:
    return python_targets.batch_python_targets_by_package(targets) or [list(targets)]


def _run_pydoclint_batches(root: Path, batches: list[list[str]]) -> int:
    batch_count = len(batches)
    target_count = sum(len(batch) for batch in batches)
    emit_line(f'Running pydoclint: {target_count} target(s) across {batch_count} batch(es).')
    worker_count = _pydoclint_workers(batch_count)
    rows = map_ordered_tasks(
        batches,
        runner=lambda batch: _run_pydoclint_batch(root, batch),
        workers=worker_count,
    )
    exit_code = 0
    for row in rows:
        code = int(row['exit_code'])
        if code != 0 and exit_code == 0:
            exit_code = code
        if code != 0:
            _emit_pydoclint_failure(row['result'], code)
    if exit_code == 0:
        elapsed = sum(float(row['seconds']) for row in rows)
        emit_line(
            f'Pydoclint passed: {target_count} target(s) '
            f'with {worker_count} worker(s), cumulative subprocess={elapsed:.2f}s.'
        )
    return exit_code


def _run_pydoclint_batch(root: Path, batch: list[str]) -> dict:
    started = perf_counter()
    result = run_process_command(
        [
            sys.executable,
            str(root / _PYDOCLINT_RUNNER_PATH),
            '--config',
            'pyproject.toml',
            *batch,
        ],
        cwd=root,
        capture_output=True,
    )
    return {
        'batch': list(batch),
        'result': result,
        'exit_code': command_exit_code(result),
        'seconds': perf_counter() - started,
    }


def _pydoclint_workers(batch_count: int) -> int:
    count = max(1, int(batch_count or 1))
    override = _env_int(WORKERS_ENV)
    if override is not None:
        return min(count, override)
    cpu_count = available_cpu_count()
    return min(count, max(1, cpu_count // 3))


def _env_int(name: str) -> int | None:
    raw = os.environ.get(name)
    if raw is None or not raw.strip() or raw.strip().lower() == 'auto':
        return None
    try:
        value = int(raw)
    except ValueError:
        return None
    return max(1, value)


def _emit_pydoclint_failure(result: object, exit_code: int) -> None:
    emit_line(f'Failed: Running pydoclint (exit code {exit_code})')
    _emit_captured_output('pydoclint stdout', command_stdout(result))
    _emit_captured_output('pydoclint stderr', command_stderr(result))


def _emit_captured_output(label: str, output: str) -> None:
    if not output.strip():
        return
    emit_line(f'{label}:')
    for line in output.rstrip().splitlines():
        emit_line(line)


def _compute_fingerprint(root: Path, targets: list[str]) -> str | None:
    return compute_file_fingerprint(
        root, targets, static_paths=[root / _CONFIG_PATH, Path(__file__)]
    )


def _run_with_cache_if_possible(root: Path, targets: list[str]) -> int | None:
    return run_scoped_batch_cache_if_possible(
        root=root,
        targets=targets,
        spec=_SCOPED_CACHE,
        batch_builder=_target_batches,
        fingerprint_for_targets=lambda items: _compute_fingerprint(root, list(items)),
        run_batches=lambda batches: _run_pydoclint_batches(root, batches),
        emit_cache_hit=lambda: emit_check_skip('Pydoclint', reason='cache hit'),
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
