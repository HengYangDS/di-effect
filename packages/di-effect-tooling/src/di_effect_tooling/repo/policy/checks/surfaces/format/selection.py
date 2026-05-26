"""Format selection inspection helpers.

Responsibility: resolve repository policy scope and collect governed format-selection violations.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository inspection logic only; no CLI bootstrap or terminal report emission.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

from attrs import field
from attrs import frozen

from di_effect_tooling.format.policy.checks import collect_disallowed_file_violations
from di_effect_tooling.format.policy.checks import collect_extension_violations
from di_effect_tooling.format.policy.checks import collect_json_allowlist_violations
from di_effect_tooling.format.policy.checks import collect_json_violations
from di_effect_tooling.format.policy.exceptions import build_format_exception_report
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.paths.strings import normalize_repo_paths

# ============================================================================
# Public API
# ============================================================================


@frozen
class FormatSelectionCheckResult:
    """Resolved format-selection check data for one CLI run."""

    scope_paths: tuple[str, ...] | None
    scope_error: str | None
    file_violations: tuple[tuple[str, str], ...] = field(factory=tuple, converter=tuple)
    violations: tuple[tuple[str, str], ...] = field(factory=tuple, converter=tuple)
    json_violations: tuple[tuple[str, str], ...] = field(factory=tuple, converter=tuple)
    json_allowlist_violations: tuple[str, ...] = field(factory=tuple, converter=tuple)
    exception_issues: tuple[str, ...] = field(factory=tuple, converter=tuple)


def normalize_format_selection_scope_paths(paths: Sequence[str]) -> list[str]:
    """Normalize raw scope paths to stable repo-relative POSIX strings."""
    return list(normalize_repo_paths(paths))


def resolve_format_selection_scope_paths(
    root: Path,
    *,
    changed_only: bool,
    base: str | None,
    head: str | None,
) -> tuple[tuple[str, ...] | None, str | None]:
    """Resolve changed-file scope paths for format-selection checks."""
    if not changed_only:
        return None, None
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None, 'failed to resolve changed files for --changed-only scope'
    return tuple(normalize_format_selection_scope_paths(changed)), None


def collect_format_selection_check_result(
    root: Path,
    *,
    changed_only: bool,
    base: str | None,
    head: str | None,
) -> FormatSelectionCheckResult:
    """Collect one full format-selection check result."""
    scope_paths, scope_error = resolve_format_selection_scope_paths(
        root,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    if scope_error:
        return FormatSelectionCheckResult(
            scope_paths=scope_paths,
            scope_error=scope_error,
            file_violations=(),
            violations=(),
            json_violations=(),
            json_allowlist_violations=(),
            exception_issues=(),
        )
    registry_report = build_format_exception_report(root)
    return FormatSelectionCheckResult(
        scope_paths=scope_paths,
        scope_error=None,
        file_violations=tuple(collect_disallowed_file_violations(root, scope_paths)),
        violations=tuple(collect_extension_violations(root, scope_paths)),
        json_violations=tuple(collect_json_violations(root, scope_paths)),
        json_allowlist_violations=tuple(collect_json_allowlist_violations(root, scope_paths)),
        exception_issues=tuple(_format_exception_issues(registry_report)),
    )


def has_format_selection_issues(result: FormatSelectionCheckResult) -> bool:
    """Return whether one format-selection result contains violations."""
    return any(
        (
            result.violations,
            result.file_violations,
            result.json_violations,
            result.json_allowlist_violations,
            result.exception_issues,
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _format_exception_issues(registry_report: dict) -> list[str]:
    issues = [str(issue) for issue in registry_report.get('issues', [])]
    for entry in registry_report.get('expired', []):
        if not isinstance(entry, dict):
            continue
        issues.append(
            'Expired format exception: {} (owner={}, expires_on={})'.format(
                entry.get('path', '?'),
                entry.get('owner', '?'),
                entry.get('expires_on', '?'),
            )
        )
    return issues
