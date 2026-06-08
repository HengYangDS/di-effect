"""Package-owned mypy CLI runtime.

Responsibility: expose the canonical mypy CLI and execute scoped mypy runs.
Usage: invoke via `di-effect repo check quality mypy`.
Boundary: CLI binding, command execution, and cache logic only.
"""

# ============================================================================
# Imports
# ============================================================================

import functools
import importlib.util
import os
import sys
from functools import partial
from pathlib import Path
from types import ModuleType
from typing import Annotated
from typing import cast

import di_effect_tooling.python.cli.mypy.cache as cache_runtime
import di_effect_tooling.python.cli.mypy.context as context_runtime
import di_effect_tooling.python.cli.mypy.execution as execution_runtime
import di_effect_tooling.python.env_roots as python_env_roots
import di_effect_tooling.repo.python.targets as python_targets
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import run_cyclopts_prepared_command
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.execution.timed import run_timed_command
from di_effect_tooling.python.policy import load_python_config
from di_effect_tooling.python.policy import parse_python_major_minor
from di_effect_tooling.python.policy import require_python_config_value
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.python.target_files import merge_scoped_target_paths
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.workflow.caching.scoped_batch_cache import ScopedBatchCacheSpec
from di_effect_tooling.workflow.caching.scoped_batch_cache import compute_file_fingerprint
from di_effect_tooling.workflow.caching.scoped_batch_cache import run_scoped_batch_cache_if_possible

# ============================================================================
# Bootstrap
# ============================================================================

_SCRIPT_PATH = Path(__file__).resolve().with_name('__main__.py')

# ============================================================================
# Types and Constants
# ============================================================================

MYPY_ENV_OVERRIDE = 'DI_EFFECT_MYPY_PYTHON'
MYPY_ENV_ROOTS_ENV = 'DI_EFFECT_MYPY_ENV_ROOTS'
_PREFERRED_ENV_NAMES = (
    'py312',
    'py313',
    'py314',
)
_DMYPY_FALLBACK_CODE = 2
_DMYPY_MIN_TARGETS_ENV = 'DI_EFFECT_MYPY_DAEMON_MIN_TARGETS'
_DMYPY_MIN_TARGETS_DEFAULT = 25
CACHE_ENV = 'DI_EFFECT_MYPY_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MYPY_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/quality/mypy.json')
_CONFIG_PATH = Path('pyproject.toml')
_MODULE = sys.modules[__name__]
_SCOPED_CACHE = ScopedBatchCacheSpec(
    CACHE_ENV,
    CACHE_PATH_ENV,
    DEFAULT_CACHE_PATH,
    CACHE_VERSION,
    frozenset(python_targets.PYTHON_CACHEABLE_TARGET_SUFFIXES),
)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.quality.mypy')
_EXPLICIT_OPTIONS = {
    'daemon': ('--daemon', '--no-daemon'),
    'targets_file': ('--targets-file',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Run mypy with SSOT Python target.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def command(
    *paths: Annotated[
        Path,
        cyclopts.Parameter(
            name='PATHS',
            help='Files or directories to type-check (defaults to full config).',
        ),
    ],
    daemon: Annotated[
        bool | None,
        cyclopts.Parameter(
            name='--daemon',
            negative='--no-daemon',
            help='Use dmypy daemon for incremental speedups.',
            show_default=False,
        ),
    ] = None,
    targets_file: Annotated[
        Path | None,
        cyclopts.Parameter(
            name='--targets-file',
            help='File containing newline-delimited target paths.',
            show_default=False,
        ),
    ] = None,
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
    """Run mypy with SSOT Python target."""
    return run_cyclopts_prepared_command(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
        runner=run,
        script_path=_SCRIPT_PATH,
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
    """Execute one prepared mypy payload."""
    root = repo_root()
    target = _parse_python_version(_load_target(root))
    effective_target, python_exe = _resolve_execution_context(target)
    env = _build_run_env()
    targets = _resolve_run_targets(root, args)
    use_daemon = _resolve_daemon(getattr(args, 'daemon', None), targets)
    cached_code = _run_with_cache_if_possible(
        root,
        env,
        python_exe,
        targets,
        use_daemon=use_daemon,
        effective_target=effective_target,
    )
    if cached_code is not None:
        return cast('int', cached_code)
    return cast(
        'int',
        _run_mypy_targets(
            root,
            env,
            python_exe,
            targets,
            use_daemon=use_daemon,
            python_version=effective_target,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _load_target(root: Path) -> str:
    try:
        return require_python_config_value(
            load_python_config(root),
            key='mypy',
            alternate_key='default',
        )
    except ValueError as exc:
        emit_line(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc


def _parse_python_version(value: str) -> tuple[int, int]:
    try:
        return parse_python_major_minor(value, label='tool.di_effect.python.mypy')
    except ValueError as exc:
        emit_line(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc


def _resolve_run_targets(root: Path, args: object) -> list[str]:
    explicit_paths = list(getattr(args, 'paths', None) or [])
    if explicit_paths:
        return _resolve_targets(root, explicit_paths)
    return _resolve_default_targets(root)


def _can_cache_context(
    python_exe: Path,
) -> bool:
    return _current_mypy_module_path(python_exe) is not None


def _resolve_default_targets(root: Path) -> list[str]:
    return python_targets.resolve_changed_python_targets(
        root,
        roots=PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS,
    )


def _mypy_target_batches(targets: list[str], *, use_daemon: bool) -> list[list[str]]:
    if not targets:
        return [[]]
    if use_daemon:
        return [targets]
    batches = python_targets.batch_python_targets_by_package(targets)
    return batches or [targets]


def _resolve_targets(root: Path, paths: list[Path]) -> list[str]:
    return python_targets.resolve_python_targets(root, paths, expand_directories=True)


def _resolve_daemon(daemon: bool | None, targets: list[str]) -> bool:
    if daemon is not None:
        return daemon
    raw = get_env('DI_EFFECT_MYPY_DAEMON', default=None)
    if raw is not None:
        return get_env_bool('DI_EFFECT_MYPY_DAEMON', default=False)
    return len(targets) >= _resolve_dmypy_min_targets()


def _resolve_dmypy_min_targets() -> int:
    raw = get_env(_DMYPY_MIN_TARGETS_ENV, default=None)
    if raw is None:
        return _DMYPY_MIN_TARGETS_DEFAULT
    try:
        value = int_value(raw, default=_DMYPY_MIN_TARGETS_DEFAULT)
    except ValueError:
        emit_line(
            f'{_DMYPY_MIN_TARGETS_ENV} must be an integer; '
            f'using default {_DMYPY_MIN_TARGETS_DEFAULT}.',
            file=sys.stderr,
        )
        return _DMYPY_MIN_TARGETS_DEFAULT
    if value < 1:
        return 1
    return value


def _bind_helper(helper: ModuleType, helper_name: str) -> DynamicValue:
    function = getattr(helper, helper_name)
    return functools.update_wrapper(functools.partial(function, _MODULE), function)


# ============================================================================
# Module State
# ============================================================================

# Preserve imported runtime modules that private helper kernels consume via module patch points.
_PRIVATE_HELPER_BINDINGS = (
    importlib.util,
    os,
    emit_check_skip,
    emit_line,
    find_executable,
    run_command,
    run_timed_command,
    load_toml_mapping,
    python_env_roots,
    apply_pythonpath,
    compute_file_fingerprint,
    run_scoped_batch_cache_if_possible,
)
_resolve_execution_context = _bind_helper(context_runtime, 'resolve_execution_context')
_emit_no_compatible_python_error = _bind_helper(
    context_runtime,
    '_emit_no_compatible_python_error',
)
_build_run_env = _bind_helper(context_runtime, '_build_run_env')
_is_current_python = _bind_helper(context_runtime, '_is_current_python')
_current_process_has_module = _bind_helper(context_runtime, '_current_process_has_module')
_python_env_executable = _bind_helper(context_runtime, '_python_env_executable')
_primary_candidate_env_roots = _bind_helper(
    context_runtime,
    '_primary_candidate_env_roots',
)
_candidate_env_roots = _bind_helper(context_runtime, '_candidate_env_roots')
_iter_candidate_python_paths = _bind_helper(context_runtime, '_iter_candidate_python_paths')
_candidate_python_paths = _bind_helper(context_runtime, '_candidate_python_paths')
_select_python_exe = _bind_helper(context_runtime, '_select_python_exe')
_probe_mypy = _bind_helper(context_runtime, '_probe_mypy')
_probe_mypy_version = _bind_helper(context_runtime, '_probe_mypy_version')
_current_process_mypy_version = _bind_helper(context_runtime, '_current_process_mypy_version')
_warn_if_mypy_version_mismatch = _bind_helper(
    context_runtime,
    '_warn_if_mypy_version_mismatch',
)
_load_expected_mypy_version = _bind_helper(context_runtime, '_load_expected_mypy_version')
_parse_exact_requirement_version = _bind_helper(
    context_runtime,
    '_parse_exact_requirement_version',
)
_add_warning_filter = _bind_helper(context_runtime, '_add_warning_filter')
_ensure_mypy_path = _bind_helper(context_runtime, '_ensure_mypy_path')
_current_mypy_module_path = _bind_helper(cache_runtime, 'current_mypy_module_path')
_compute_fingerprint = _bind_helper(cache_runtime, 'compute_fingerprint')
_run_with_cache_if_possible = _bind_helper(cache_runtime, 'run_with_cache_if_possible')
_run_mypy_targets = _bind_helper(execution_runtime, 'run_mypy_targets')
_run_mypy_batches = _bind_helper(execution_runtime, 'run_mypy_batches')
_run_mypy = _bind_helper(execution_runtime, 'run_mypy')
_probe_dmypy = _bind_helper(execution_runtime, 'probe_dmypy')
_run_dmypy = _bind_helper(execution_runtime, 'run_dmypy')

# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
