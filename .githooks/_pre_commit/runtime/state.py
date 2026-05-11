"""Private pre-commit state helpers and bindings."""

# ============================================================================
# Imports
# ============================================================================

from functools import partial
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Union

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreCommitStateRuntimeBindings:
    """Bound root-artifact state helpers for one pre-commit runtime assembly."""

    is_root_artifact_check_fresh: Callable[[Path], bool]
    mark_root_artifact_check_success: Callable[[Path], None]
    should_run_root_artifact_check: Callable[[Path], bool]


def _build_pre_commit_state_runtime_bindings(
    *,
    cache_relative: Path,
    ttl_seconds: float,
    force_root_artifact_check: Callable[[], bool],
    now: Callable[[], float],
    open_text: Callable[..., Any],
) -> _PreCommitStateRuntimeBindings:
    """Return bound root-artifact state helpers for one runtime assembly."""
    is_root_artifact_check_fresh = partial(
        _is_root_artifact_check_fresh,
        cache_relative=cache_relative,
        ttl_seconds=ttl_seconds,
        now=now,
    )
    mark_root_artifact_check_success = partial(
        _mark_root_artifact_check_success,
        cache_relative=cache_relative,
        now=now,
        open_text=open_text,
    )
    should_run_root_artifact_check = partial(
        _should_run_root_artifact_check,
        force_root_artifact_check=force_root_artifact_check,
        is_root_artifact_check_fresh=is_root_artifact_check_fresh,
    )
    return _PreCommitStateRuntimeBindings(
        is_root_artifact_check_fresh=is_root_artifact_check_fresh,
        mark_root_artifact_check_success=mark_root_artifact_check_success,
        should_run_root_artifact_check=should_run_root_artifact_check,
    )


def _root_artifact_cache_path(repo_root: Path, *, cache_relative: Path) -> Path:
    """Return cache marker path for root-artifact checks."""
    return repo_root / cache_relative


def _current_time_value(now: Union[float, Callable[[], float]]) -> float:
    """Return a concrete timestamp from an eager value or zero-argument clock."""
    if isinstance(now, (int, float)):
        return float(now)
    return float(now())


def _is_root_artifact_check_fresh(
    repo_root: Path,
    *,
    cache_relative: Path,
    ttl_seconds: float,
    now: Union[float, Callable[[], float]],
) -> bool:
    """Return whether one cached root-artifact check is still fresh."""
    cache_path = _root_artifact_cache_path(repo_root, cache_relative=cache_relative)
    current_time = _current_time_value(now)
    try:
        age = current_time - cache_path.stat().st_mtime
    except FileNotFoundError:
        return False
    return age < ttl_seconds


def _mark_root_artifact_check_success(
    repo_root: Path,
    *,
    cache_relative: Path,
    now: Union[float, Callable[[], float]],
    open_text: Callable[..., Any],
) -> None:
    """Write or update the cache marker for one successful root-artifact check."""
    cache_path = _root_artifact_cache_path(repo_root, cache_relative=cache_relative)
    current_time = _current_time_value(now)
    with open_text(cache_path, mode='w', ensure_parent=True) as handle:
        handle.write(f'ts={current_time:.3f}\n')


def _should_run_root_artifact_check(
    repo_root: Path,
    *,
    force_root_artifact_check: Callable[[], bool],
    is_root_artifact_check_fresh: Callable[[Path], bool],
) -> bool:
    """Return whether root artifact healing and policy steps must execute."""
    if force_root_artifact_check():
        return True
    return not is_root_artifact_check_fresh(repo_root)
