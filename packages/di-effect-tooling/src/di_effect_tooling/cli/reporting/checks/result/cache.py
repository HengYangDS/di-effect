"""Cached check-result reporting adapters.

Responsibility: adapt cache-aware checks to the standard check terminal contract.
Usage: call from CLI surfaces that share fingerprint-backed check lifecycles.
Boundary: report orchestration only; no scanning, cache mutation policy, or CLI parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.cli.reporting.checks.report import emit_check_failure_report
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.runtime_support.cache import FingerprintCacheState
from di_effect_tooling.cli.runtime_support.cache import resolve_fingerprint_cache_state
from di_effect_tooling.cli.runtime_support.cache import save_cache_fingerprint

# ============================================================================
# Public API
# ============================================================================


@frozen
class FingerprintIssueCheckCache:
    """Fingerprint cache declaration for one issue-check workflow."""

    cache_env: str
    cache_path_env: str
    default_path: Path
    version: int
    key: str
    fingerprint_provider: Callable[[Path], Optional[str]]
    save_extra_provider: Optional[Callable[[Path], Optional[Mapping[str, object]]]] = None


def fingerprint_issue_check_cache(
    surface: object,
    *,
    fingerprint_provider: Callable[[Path], Optional[str]],
    repo_state_provider: Optional[Callable[[Path], Optional[object]]] = None,
    save_extra_provider: Optional[Callable[[Path], Optional[Mapping[str, object]]]] = None,
) -> FingerprintIssueCheckCache:
    """Build one cache declaration from a surface-owned cache contract."""
    extra_provider = save_extra_provider or _repo_state_extra_provider(repo_state_provider)
    return FingerprintIssueCheckCache(
        cache_env=_surface_str(surface, 'CACHE_ENV'),
        cache_path_env=_surface_str(surface, 'CACHE_PATH_ENV'),
        default_path=_surface_path(surface, 'DEFAULT_CACHE_PATH'),
        version=_surface_int(surface, 'CACHE_VERSION'),
        key=_surface_str(surface, 'CACHE_KEY'),
        fingerprint_provider=fingerprint_provider,
        save_extra_provider=extra_provider,
    )


def positional_fingerprint_issue_check_cache(
    argv: Sequence[str],
    surface: object,
    *,
    fingerprint_provider: Callable[[Path, Sequence[str]], Optional[str]],
) -> FingerprintIssueCheckCache:
    """Build a root cache declaration scoped by positional path arguments."""
    positional_args = tuple(token for token in argv if not str(token).startswith('-'))
    return fingerprint_issue_check_cache(
        surface,
        fingerprint_provider=lambda root: fingerprint_provider(root, positional_args),
    )


def scoped_fingerprint_issue_check_cache(
    args: object,
    surface: object,
    *,
    fingerprint_provider: Callable[..., Optional[str]],
    repo_state_provider: Optional[Callable[[Path], Optional[object]]] = None,
) -> FingerprintIssueCheckCache:
    """Build a changed-scope cache declaration from parsed check arguments."""
    paths = tuple(getattr(args, 'paths', ()) or ())
    changed_only = bool(getattr(args, 'changed_only', False))
    base = getattr(args, 'base', None)
    head = getattr(args, 'head', None)

    def _fingerprint(root: Path) -> Optional[str]:
        return fingerprint_provider(
            root,
            explicit_paths=paths or None,
            changed_only=changed_only,
            base=base,
            head=head,
        )

    def _cache_extra(root: Path) -> Optional[Mapping[str, object]]:
        if repo_state_provider is None or paths or changed_only or base or head:
            return None
        repo_state = repo_state_provider(root)
        return None if repo_state is None else {'repo_state': repo_state}

    return fingerprint_issue_check_cache(
        surface,
        fingerprint_provider=_fingerprint,
        save_extra_provider=_cache_extra if repo_state_provider is not None else None,
    )


def run_fingerprint_check(
    *,
    title: str,
    root: Path,
    cache_env: str,
    cache_path_env: str,
    default_path: Path,
    cache_version: int,
    cache_key: str,
    fingerprint_provider: Callable[[], Optional[str]],
    run_check: Callable[[FingerprintCacheState], int],
    cache_hit_predicate: Optional[Callable[[FingerprintCacheState], bool]] = None,
    value: Optional[bool] = None,
    path_value: Optional[str] = None,
    check_version: bool = True,
    emit_skip: Callable[..., None] = emit_check_skip,
    save_fingerprint: Callable[..., None] = save_cache_fingerprint,
    save_predicate: Optional[Callable[[FingerprintCacheState], bool]] = None,
    save_extra_provider: Optional[
        Callable[[FingerprintCacheState], Optional[Mapping[str, object]]]
    ] = None,
) -> int:
    """Resolve and run one fingerprint-backed check result."""
    cache_state = resolve_fingerprint_cache_state(
        root=root,
        cache_env=cache_env,
        cache_path_env=cache_path_env,
        default_path=default_path,
        version=cache_version,
        key=cache_key,
        fingerprint_provider=fingerprint_provider,
        value=value,
        path_value=path_value,
        check_version=check_version,
    )
    return _run_fingerprint_check_result(
        title=title,
        cache_state=cache_state,
        cache_key=cache_key,
        cache_version=cache_version,
        run_check=run_check,
        cache_hit_predicate=cache_hit_predicate,
        emit_skip=emit_skip,
        save_fingerprint=save_fingerprint,
        save_predicate=save_predicate,
        save_extra_provider=save_extra_provider,
    )


def run_fingerprint_issue_check(
    *,
    title: str,
    root: Path,
    cache_env: str,
    cache_path_env: str,
    default_path: Path,
    cache_version: int,
    cache_key: str,
    fingerprint_provider: Callable[[], Optional[str]],
    collect_issues: Callable[[], Sequence[str]],
    hint: Optional[str] = None,
    rows: Sequence[Tuple[str, Any]] = (),
    rows_provider: Optional[Callable[[FingerprintCacheState], Sequence[Tuple[str, Any]]]] = None,
    issue_title: str = 'Issues',
    success_title: Optional[str] = None,
    success_detail: Optional[str] = None,
    value: Optional[bool] = None,
    path_value: Optional[str] = None,
    check_version: bool = True,
    emit_skip: Callable[..., None] = emit_check_skip,
    save_fingerprint: Callable[..., None] = save_cache_fingerprint,
    save_extra_provider: Optional[
        Callable[[FingerprintCacheState], Optional[Mapping[str, object]]]
    ] = None,
) -> int:
    """Resolve, run, emit, and persist one standard fingerprint-backed issue check."""
    cache_state = resolve_fingerprint_cache_state(
        root=root,
        cache_env=cache_env,
        cache_path_env=cache_path_env,
        default_path=default_path,
        version=cache_version,
        key=cache_key,
        fingerprint_provider=fingerprint_provider,
        value=value,
        path_value=path_value,
        check_version=check_version,
    )
    return _run_fingerprint_issue_check_result(
        title=title,
        cache_state=cache_state,
        cache_key=cache_key,
        cache_version=cache_version,
        collect_issues=collect_issues,
        hint=hint,
        rows=rows_provider(cache_state) if rows_provider is not None else rows,
        issue_title=issue_title,
        success_title=success_title,
        success_detail=success_detail,
        emit_skip=emit_skip,
        save_fingerprint=save_fingerprint,
        save_extra_provider=save_extra_provider,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_fingerprint_issue_check_result(
    *,
    title: str,
    cache_state: FingerprintCacheState,
    cache_key: str,
    cache_version: int,
    collect_issues: Callable[[], Sequence[str]],
    hint: Optional[str] = None,
    rows: Sequence[Tuple[str, Any]] = (),
    issue_title: str = 'Issues',
    success_title: Optional[str] = None,
    success_detail: Optional[str] = None,
    emit_skip: Callable[..., None] = emit_check_skip,
    save_fingerprint: Callable[..., None] = save_cache_fingerprint,
    save_extra_provider: Optional[
        Callable[[FingerprintCacheState], Optional[Mapping[str, object]]]
    ] = None,
) -> int:
    def _run_miss(_cache_state: FingerprintCacheState) -> int:
        issue_list = tuple(collect_issues())
        if issue_list:
            emit_check_failure_report(
                title,
                rows=rows,
                issues=issue_list,
                hint=hint,
                issue_title=issue_title,
            )
            return 1
        emit_check_success(success_title or title, detail=success_detail)
        return 0

    return _run_fingerprint_check_result(
        title=title,
        cache_state=cache_state,
        cache_key=cache_key,
        cache_version=cache_version,
        emit_skip=emit_skip,
        save_fingerprint=save_fingerprint,
        save_extra_provider=save_extra_provider,
        run_check=_run_miss,
    )


def _run_fingerprint_check_result(
    *,
    title: str,
    cache_state: FingerprintCacheState,
    cache_key: str,
    cache_version: int,
    run_check: Callable[[FingerprintCacheState], int],
    cache_hit_predicate: Optional[Callable[[FingerprintCacheState], bool]] = None,
    emit_skip: Callable[..., None] = emit_check_skip,
    save_fingerprint: Callable[..., None] = save_cache_fingerprint,
    save_predicate: Optional[Callable[[FingerprintCacheState], bool]] = None,
    save_extra_provider: Optional[
        Callable[[FingerprintCacheState], Optional[Mapping[str, object]]]
    ] = None,
) -> int:
    if cache_state.hit and (cache_hit_predicate is None or cache_hit_predicate(cache_state)):
        emit_skip(title, reason='cache hit')
        return 0
    exit_code = run_check(cache_state)
    if exit_code == 0 and (save_predicate is None or save_predicate(cache_state)):
        if save_extra_provider is None:
            save_fingerprint(
                path=cache_state.path,
                entries=cache_state.entries,
                key=cache_key,
                fingerprint=cache_state.fingerprint,
                version=cache_version,
            )
        else:
            save_fingerprint(
                path=cache_state.path,
                entries=cache_state.entries,
                key=cache_key,
                fingerprint=cache_state.fingerprint,
                version=cache_version,
                extra=save_extra_provider(cache_state),
            )
    return exit_code


def _surface_str(surface: object, name: str) -> str:
    value = getattr(surface, name)
    if not isinstance(value, str):
        raise TypeError(f'{name} must be a string')
    return value


def _repo_state_extra_provider(
    repo_state_provider: Optional[Callable[[Path], Optional[object]]],
) -> Optional[Callable[[Path], Optional[Mapping[str, object]]]]:
    if repo_state_provider is None:
        return None

    def _extra(root: Path) -> Optional[Mapping[str, object]]:
        repo_state = repo_state_provider(root)
        return None if repo_state is None else {'repo_state': repo_state}

    return _extra


def _surface_int(surface: object, name: str) -> int:
    value = getattr(surface, name)
    if not isinstance(value, int):
        raise TypeError(f'{name} must be an int')
    return value


def _surface_path(surface: object, name: str) -> Path:
    value = getattr(surface, name)
    if not isinstance(value, Path):
        raise TypeError(f'{name} must be a path')
    return value
