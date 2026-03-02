"""Run-tests CLI argument helpers.

Responsibility: Assemble run_tests CLI args from structured options.
Usage: Call append_run_tests_args in test runner scripts.
Boundary: No filesystem or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'append_run_tests_args',
]

# ============================================================================
# Types and Constants
# ============================================================================

_FLAG_OPTIONS: Tuple[Tuple[str, str], ...] = (
    ('--no-env-file', 'no_env_file'),
    ('--skip-registry-sync', 'skip_registry_sync'),
    ('--verbose-output', 'verbose_output'),
    ('--fast', 'fast'),
    ('--no-coverage', 'no_coverage'),
    ('--no-cov-fail', 'no_cov_fail'),
    ('--no-report', 'no_report'),
)
_VALUE_OPTIONS: Tuple[Tuple[str, str], ...] = (
    ('--env-file', 'env_file'),
    ('--report-dir', 'report_dir'),
    ('--report-name', 'report_name'),
)
_OPTIONAL_OPTIONS: Tuple[Tuple[str, str], ...] = (
    ('--cov-fail-under', 'cov_fail_under'),
    ('--cov-epsilon', 'cov_epsilon'),
    ('--workers', 'workers'),
    ('--maxfail', 'maxfail'),
    ('--durations', 'durations'),
)
_ALLURE_VALUE_OPTIONS: Tuple[Tuple[str, str], ...] = (
    ('--allure-results-dir', 'allure_results_dir'),
    ('--allure-report-dir', 'allure_report_dir'),
)
_ALLURE_FLAG_OPTIONS: Tuple[Tuple[str, str], ...] = (
    ('--allure-single-file', 'allure_single_file'),
)

# ============================================================================
# Public API
# ============================================================================


def append_run_tests_args(
    run_args: List[str],
    args: Any,
    *,
    overrides: Optional[Mapping[str, object]] = None,
    pytest_args: Optional[Sequence[str]] = None,
) -> None:
    """Append run_tests CLI args based on the provided options.

    Args:
        run_args (List[str]): Command args list to extend.
        args (Any): Parsed CLI args namespace.
        overrides (Optional[Mapping[str, object]]): Optional override mapping.
        pytest_args (Optional[Sequence[str]]): Explicit pytest args override.
    """
    _append_flags(run_args, args, overrides, _FLAG_OPTIONS)
    _append_values(run_args, args, overrides, _VALUE_OPTIONS)
    _append_optionals(run_args, args, overrides, _OPTIONAL_OPTIONS)

    if _get_value(args, overrides, 'allure'):
        run_args.append('--allure')
        _append_values(run_args, args, overrides, _ALLURE_VALUE_OPTIONS)
        _append_flags(run_args, args, overrides, _ALLURE_FLAG_OPTIONS)

    effective_pytest_args = _resolve_pytest_args(args, overrides, pytest_args)
    if effective_pytest_args:
        run_args.append('--pytest-args')
        run_args.extend(effective_pytest_args)


# ============================================================================
# Private Helpers
# ============================================================================


def _get_value(args: Any, overrides: Optional[Mapping[str, object]], name: str) -> object:
    """Return value."""
    if overrides and name in overrides:
        return overrides[name]
    return getattr(args, name, None)


def _append_flags(
    run_args: List[str],
    args: Any,
    overrides: Optional[Mapping[str, object]],
    options: Tuple[Tuple[str, str], ...],
) -> None:
    """Return append flags."""
    for flag, name in options:
        if _get_value(args, overrides, name):
            run_args.append(flag)


def _append_values(
    run_args: List[str],
    args: Any,
    overrides: Optional[Mapping[str, object]],
    options: Tuple[Tuple[str, str], ...],
) -> None:
    """Return append values."""
    for flag, name in options:
        value = _get_value(args, overrides, name)
        if value:
            run_args.extend([flag, str(value)])


def _append_optionals(
    run_args: List[str],
    args: Any,
    overrides: Optional[Mapping[str, object]],
    options: Tuple[Tuple[str, str], ...],
) -> None:
    """Return append optionals."""
    for flag, name in options:
        value = _get_value(args, overrides, name)
        if value is not None:
            run_args.extend([flag, str(value)])


def _resolve_pytest_args(
    args: Any,
    overrides: Optional[Mapping[str, object]],
    pytest_args: Optional[Sequence[str]],
) -> Optional[Sequence[str]]:
    """Resolve pytest args."""
    if pytest_args is not None:
        return pytest_args
    value = _get_value(args, overrides, 'pytest_args')
    if not value:
        return None
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value]
    if isinstance(value, str):
        return [value]
    return [str(value)]
