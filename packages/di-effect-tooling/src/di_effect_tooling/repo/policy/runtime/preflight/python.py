"""Python-quality policy preflight probes.

Responsibility: Short-circuit cached Python quality checks before process spawning.
Usage: Imported by the policy preflight dispatcher for Python-oriented step labels.
Boundary: Probe Python caches only; evidence emission stays outside this module.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

import di_effect_tooling.repo.python.targets as python_targets
import di_effect_tooling.repo.python_portability.py36_cache as py36_cache
from di_effect_tooling.cli.runtime_support.cache import load_cache_entries
from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_compact_cli_args
from di_effect_tooling.repo.python.target_files import merge_scoped_target_strings
from di_effect_tooling.workflow.caching.scoped_batch_cache import all_batches_cached
from di_effect_tooling.workflow.caching.scoped_batch_cache import can_cache_file_targets

from .cache_hits.core import bound_cache_entry_matches
from .cache_hits.core import env_mapping_enabled
from .cache_hits.core import resolve_bound_cache_entries
from .cache_hits.entrypoints import entrypoint_cache_hit
from .cache_hits.entrypoints import resolve_probe_payload
from .cache_hits.model import PreflightCacheBindingSpec
from .cache_hits.model import PythonEntryPointProbeSpec

# ============================================================================
# Types and Constants
# ============================================================================

_DOCSTRING_COMMAND_MIN_PARTS = 2
_DOCSTRING_CONFIG_FLAG_INDEX = 0
_DOCSTRING_CONFIG_PATH_INDEX = 1
_DOCSTRING_TARGETS_START_INDEX = 2
_PYTHON_TARGET_SUFFIXES = set(python_targets.PYTHON_CACHEABLE_TARGET_SUFFIXES)
_TARGETS_FILE_FLAG = '--targets-file'
_PYDOCLINT_MODULE = 'di_effect_tooling.python.cli.pydoclint'
_MYPY_MODULE = 'di_effect_tooling.python.cli.mypy.control'
_DOCSTRING_COVERAGE_MODULE = 'di_effect_tooling.python.cli.docstr_coverage'
_PY36_COMPAT_MODULE = 'di_effect_tooling.repo.policy.checks.cli.portability.py36'
_COMMON_FLAG_OPTIONS: Dict[str, Tuple[str, object]] = {'--log-json': ('log_json', True)}
_COMMON_VALUE_OPTIONS: Dict[str, str] = {
    '--config': 'config_path',
    '--config-section': 'config_section',
    _TARGETS_FILE_FLAG: 'targets_file',
}
_MYPY_FLAG_OPTIONS: Dict[str, Tuple[str, object]] = {
    '--daemon': ('daemon', True),
    '--no-daemon': ('daemon', False),
    **_COMMON_FLAG_OPTIONS,
}

# ============================================================================
# Public API
# ============================================================================


def pydoclint_preflight_cache_hit(root: Path, step: dict, step_env: Dict[str, str]) -> bool:
    """Return whether pydoclint cache can skip this step before spawning a process."""
    import di_effect_tooling.python.cli.pydoclint as run_pydoclint

    probe_spec = PythonEntryPointProbeSpec.from_authority(
        run_pydoclint,
        module=_PYDOCLINT_MODULE,
    )
    payload = resolve_probe_payload(step, step_env, spec=probe_spec)
    if payload is None:
        return False
    targets = _resolve_command_targets(
        root,
        payload,
        default_targets=run_pydoclint._resolve_default_targets(root),
        flag_options=_COMMON_FLAG_OPTIONS,
        value_options=_COMMON_VALUE_OPTIONS,
    )

    def fingerprint_for_targets(items: Sequence[str]) -> Optional[str]:
        """Return the scoped pydoclint fingerprint for one candidate batch."""
        return run_pydoclint._compute_fingerprint(root, list(items))

    return _python_batch_cache_hit(
        root,
        step_env,
        targets,
        binding=probe_spec.binding,
        fingerprint_for_targets=fingerprint_for_targets,
    )


def mypy_preflight_cache_hit(root: Path, step: dict, step_env: Dict[str, str]) -> bool:
    """Return whether mypy cache can skip this step before spawning a process."""
    import di_effect_tooling.python.cli.mypy.control as run_mypy

    probe_spec = PythonEntryPointProbeSpec.from_authority(
        run_mypy,
        module=_MYPY_MODULE,
    )
    payload = resolve_probe_payload(step, step_env, spec=probe_spec)
    if payload is None:
        return False
    if not _mypy_preflight_env_is_stable(step_env, run_mypy):
        return False
    targets = _resolve_command_targets(
        root,
        payload,
        default_targets=run_mypy._resolve_default_targets(root),
        flag_options=_MYPY_FLAG_OPTIONS,
        value_options=_COMMON_VALUE_OPTIONS,
    )
    target = run_mypy._parse_python_version(run_mypy._load_target(root))
    effective_target = target
    python_exe = run_mypy._select_python_exe()
    allow_typed_ast_fallback = env_mapping_enabled(
        step_env,
        run_mypy.MYPY_TYPED_AST_FALLBACK_ENV,
        default=True,
    )
    if run_mypy._requires_typed_ast(target) and not run_mypy._has_typed_ast(python_exe):
        if not allow_typed_ast_fallback:
            return False
        effective_target = run_mypy._typed_ast_fallback_target(target)
    if not run_mypy._can_cache_context(
        python_exe,
        target,
        effective_target,
        allow_typed_ast_fallback=allow_typed_ast_fallback,
    ):
        return False
    env = run_mypy.apply_pythonpath()
    run_mypy._add_warning_filter(env, 'ignore::DeprecationWarning')
    run_mypy._ensure_mypy_path(env)

    def fingerprint_for_targets(items: Sequence[str]) -> Optional[str]:
        """Return the scoped mypy fingerprint for one candidate batch."""
        return cast(
            Optional[str],
            run_mypy._compute_fingerprint(
                root,
                list(items),
                python_exe=python_exe,
                python_version=effective_target,
                env=env,
            ),
        )

    return _python_batch_cache_hit(
        root,
        step_env,
        targets,
        binding=probe_spec.binding,
        fingerprint_for_targets=fingerprint_for_targets,
    )


def docstring_coverage_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether docstring-coverage cache can skip this step before spawning a process."""
    import di_effect_tooling.python.cli.docstr_coverage as run_docstr_coverage

    probe_spec = PythonEntryPointProbeSpec.from_authority(
        run_docstr_coverage,
        module=_DOCSTRING_COVERAGE_MODULE,
    )
    payload = resolve_probe_payload(step, step_env, spec=probe_spec)
    if payload is None or len(payload) < _DOCSTRING_COMMAND_MIN_PARTS:
        return False
    if payload[_DOCSTRING_CONFIG_FLAG_INDEX] != '--docstr-config':
        return False
    config_file = run_docstr_coverage.resolve_config_path(
        Path(payload[_DOCSTRING_CONFIG_PATH_INDEX]),
        root=root,
    )
    if not config_file:
        return False
    target_payload = payload[_DOCSTRING_TARGETS_START_INDEX:]
    explicit_targets = _resolve_command_targets(root, target_payload)
    if target_payload and not explicit_targets:
        return False
    paths = run_docstr_coverage._resolve_cache_paths(
        config_file,
        [Path(item) for item in explicit_targets],
        root,
    )
    if not paths:
        return False
    fingerprint = run_docstr_coverage._compute_fingerprint(
        config_file,
        paths,
        root,
    )
    if not fingerprint:
        return False
    output_path = run_docstr_coverage._default_output_path(root)
    if not output_path.exists():
        return False
    scoped_key = run_docstr_coverage._cache_key(config_file, paths)
    return bound_cache_entry_matches(
        root,
        step_env,
        binding=probe_spec.binding,
        load_entries=load_cache_entries,
        key=scoped_key,
        fingerprint=fingerprint,
    )


def py36_compat_preflight_cache_hit(root: Path, step: dict, step_env: Dict[str, str]) -> bool:
    """Return whether Python 3.6 compatibility cache can skip this step before spawn."""
    probe_spec = PythonEntryPointProbeSpec.from_authority(
        py36_cache,
        module=_PY36_COMPAT_MODULE,
    )
    return entrypoint_cache_hit(
        root,
        step,
        step_env,
        spec=probe_spec,
        load_entries=load_cache_entries,
        key=py36_cache.CACHE_KEY,
        fingerprint=py36_cache.compute_py36_compat_fingerprint,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _python_batch_cache_hit(
    root: Path,
    step_env: Dict[str, str],
    targets: List[str],
    *,
    binding: PreflightCacheBindingSpec,
    fingerprint_for_targets: Callable[[Sequence[str]], Optional[str]],
) -> bool:
    if not can_cache_file_targets(root, targets, suffixes=_PYTHON_TARGET_SUFFIXES):
        return False
    cache_entries = resolve_bound_cache_entries(
        root,
        step_env,
        binding=binding,
        load_entries=load_cache_entries,
    )
    return all_batches_cached(
        targets,
        cache_entries,
        batch_builder=_python_target_batches,
        fingerprint_for_targets=fingerprint_for_targets,
    )


def _resolve_command_targets(
    root: Path,
    parts: List[str],
    *,
    default_targets: Optional[List[str]] = None,
    flag_options: Optional[Dict[str, Tuple[str, object]]] = None,
    value_options: Optional[Dict[str, str]] = None,
) -> List[str]:
    parsed = parse_compact_cli_args(
        parts,
        flag_options=flag_options,
        value_options=value_options or {_TARGETS_FILE_FLAG: 'targets_file'},
        allow_positionals=True,
    )
    if parsed.error is not None:
        return []
    targets_file_value = parsed.values.get('targets_file')
    targets_file: Optional[Path] = None
    if targets_file_value is not None:
        candidate = Path(str(targets_file_value))
        targets_file = candidate if candidate.is_absolute() else root / candidate
    if targets_file is not None and not targets_file.is_file():
        return []
    inline_targets = [str(token) for token in parsed.positionals]
    if targets_file is None and not inline_targets and default_targets is not None:
        return list(default_targets)
    return merge_scoped_target_strings(
        inline_targets,
        targets_file=targets_file,
        root=root,
    )


def _python_target_batches(targets: Sequence[str]) -> List[List[str]]:
    return python_targets.batch_python_targets_by_package(list(targets)) or [list(targets)]


def _mypy_preflight_env_is_stable(step_env: Dict[str, str], run_mypy: object) -> bool:
    env_override = str(getattr(run_mypy, 'MYPY_ENV_OVERRIDE', '') or '')
    if env_override and env_override in step_env:
        return False
    env_roots = str(getattr(run_mypy, 'MYPY_ENV_ROOTS_ENV', '') or '')
    return not env_roots or env_roots not in step_env
