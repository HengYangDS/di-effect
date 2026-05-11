"""Snapshot-backed check lifecycle.

Responsibility: parse, cache, and emit checks that compare one collected snapshot.
Usage: import from checks whose semantic runtime first builds a snapshot, then derives issues.
Boundary: snapshot lifecycle and report emission only; snapshot collection semantics stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import TypeVar
from typing import Union
from typing import cast

from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_parsed_check_cli
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_failure_report
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check

# ============================================================================
# Public API
# ============================================================================

_ParsedT = TypeVar('_ParsedT')
_SnapshotT = TypeVar('_SnapshotT')


def run_snapshot_issue_check_cli(
    title: str,
    argv: Optional[Sequence[str]],
    *,
    usage: str,
    description: str,
    parse_args: Callable[[Sequence[str]], Union[str, _ParsedT]],
    collect_snapshot: Callable[[_ParsedT], _SnapshotT],
    collect_issues: Callable[[_SnapshotT, _ParsedT], Sequence[str]],
    render_success_detail: Callable[[_SnapshotT, _ParsedT], Optional[str]],
    rows_provider: Callable[[_SnapshotT, _ParsedT], Sequence[Tuple[str, object]]],
    hint: Optional[str] = None,
    root: Optional[Path] = None,
    cache_env: Optional[str] = None,
    cache_path_env: Optional[str] = None,
    default_path: Optional[Path] = None,
    cache_version: Optional[int] = None,
    cache_key: Optional[str] = None,
    fingerprint_provider: Optional[Callable[[_ParsedT], Optional[str]]] = None,
    error_exit_code: int = 2,
) -> int:
    """Parse and emit one snapshot-backed issue check with standard lifecycle."""

    def run_snapshot(parsed: object) -> int:
        typed_parsed = cast(_ParsedT, parsed)
        if cache_env is None:
            return emit_snapshot(typed_parsed)
        if (
            root is None
            or cache_path_env is None
            or default_path is None
            or cache_version is None
            or cache_key is None
            or fingerprint_provider is None
        ):
            raise ValueError('snapshot cache contract is incomplete')

        return run_fingerprint_check(
            title=title,
            root=root,
            cache_env=cache_env,
            cache_path_env=cache_path_env,
            default_path=default_path,
            cache_version=cache_version,
            cache_key=cache_key,
            fingerprint_provider=lambda: fingerprint_provider(typed_parsed),
            run_check=lambda _cache_state: emit_snapshot(typed_parsed),
        )

    def emit_snapshot(parsed: _ParsedT) -> int:
        return _emit_snapshot_issue_check(
            title,
            parsed,
            collect_snapshot=collect_snapshot,
            collect_issues=collect_issues,
            rows_provider=rows_provider,
            render_success_detail=render_success_detail,
            hint=hint,
            error_exit_code=error_exit_code,
        )

    return run_parsed_check_cli(
        title,
        argv,
        usage=usage,
        description=description,
        parse_args=parse_args,
        run_check=run_snapshot,
        error_exit_code=error_exit_code,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_snapshot_issue_check(
    title: str,
    parsed: _ParsedT,
    *,
    collect_snapshot: Callable[[_ParsedT], _SnapshotT],
    collect_issues: Callable[[_SnapshotT, _ParsedT], Sequence[str]],
    rows_provider: Callable[[_SnapshotT, _ParsedT], Sequence[Tuple[str, object]]],
    render_success_detail: Callable[[_SnapshotT, _ParsedT], Optional[str]],
    hint: Optional[str],
    error_exit_code: int,
) -> int:
    try:
        snapshot = collect_snapshot(parsed)
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        emit_check_error(title, reason=str(exc))
        return error_exit_code
    issues = tuple(collect_issues(snapshot, parsed))
    if issues:
        emit_check_failure_report(
            title,
            rows=rows_provider(snapshot, parsed),
            issues=issues,
            hint=hint,
        )
        return 1
    emit_check_success(title, detail=render_success_detail(snapshot, parsed))
    return 0
