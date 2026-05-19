"""Snapshot-backed check lifecycle.

Responsibility: parse, cache, and emit checks that compare one collected snapshot.
Usage: import from checks whose semantic runtime first builds a snapshot, then derives issues.
Boundary: snapshot lifecycle and report emission only; snapshot collection semantics stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path
from typing import TypeVar
from typing import cast

from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_parsed_check_cli
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_failure_report
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check

# ============================================================================
# Types and Constants
# ============================================================================

_ParsedT = TypeVar('_ParsedT')
_SnapshotT = TypeVar('_SnapshotT')

# ============================================================================
# Public API
# ============================================================================


def run_snapshot_issue_check_cli[ParsedT, SnapshotT](
    title: str,
    argv: Sequence[str] | None,
    *,
    usage: str,
    description: str,
    parse_args: Callable[[Sequence[str]], str | ParsedT],
    collect_snapshot: Callable[[ParsedT], SnapshotT],
    collect_issues: Callable[[SnapshotT, ParsedT], Sequence[str]],
    render_success_detail: Callable[[SnapshotT, ParsedT], str | None],
    rows_provider: Callable[[SnapshotT, ParsedT], Sequence[tuple[str, object]]],
    hint: str | None = None,
    root: Path | None = None,
    cache_env: str | None = None,
    cache_path_env: str | None = None,
    default_path: Path | None = None,
    cache_version: int | None = None,
    cache_key: str | None = None,
    fingerprint_provider: Callable[[ParsedT], str | None] | None = None,
    error_exit_code: int = 2,
) -> int:
    """Parse and emit one snapshot-backed issue check with standard lifecycle."""

    def run_snapshot(parsed: object) -> int:
        typed_parsed = cast(ParsedT, parsed)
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

    def emit_snapshot(parsed: ParsedT) -> int:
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


def _emit_snapshot_issue_check[ParsedT, SnapshotT](
    title: str,
    parsed: ParsedT,
    *,
    collect_snapshot: Callable[[ParsedT], SnapshotT],
    collect_issues: Callable[[SnapshotT, ParsedT], Sequence[str]],
    rows_provider: Callable[[SnapshotT, ParsedT], Sequence[tuple[str, object]]],
    render_success_detail: Callable[[SnapshotT, ParsedT], str | None],
    hint: str | None,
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
