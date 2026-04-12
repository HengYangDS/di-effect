"""CLI helpers for stable package metadata access and selection.

Responsibility: Bridge strict package metadata helpers into stable CLI runtime surfaces.
Usage: Use these helpers in script entrypoints that depend on tracked package metadata.
Boundary: Package catalog access plus CLI/check reporting only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.runtime import CLIError
from di_effect_tooling.repo.package_catalog import PackageRecord
from di_effect_tooling.repo.package_catalog import collect_package_records_strict
from di_effect_tooling.repo.package_catalog import resolve_package_records

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PACKAGE_METADATA_ERROR_EXIT_CODE',
    'collect_package_records_or_raise',
    'collect_package_records_or_raise_cli_error',
    'collect_package_records_or_emit_check_error',
    'resolve_package_records_or_raise',
    'resolve_package_records_or_raise_cli_error',
    'resolve_package_records_or_emit_check_error',
]

# ============================================================================
# Constants
# ============================================================================

PACKAGE_METADATA_ERROR_EXIT_CODE = 2

# ============================================================================
# Public API
# ============================================================================


def collect_package_records_or_raise(root: Optional[Path] = None) -> List[PackageRecord]:
    """Return strict package records or raise the original metadata error."""
    return collect_package_records_strict(root)


def collect_package_records_or_emit_check_error(
    title: str,
    *,
    root: Optional[Path] = None,
) -> Optional[List[PackageRecord]]:
    """Return strict package records or emit one stable check error."""
    try:
        return collect_package_records_or_raise(root=root)
    except (TypeError, ValueError) as exc:
        emit_check_error(title, reason=str(exc))
        return None


def collect_package_records_or_raise_cli_error(
    *,
    root: Optional[Path] = None,
    message_prefix: Optional[str] = None,
    hint: Optional[str] = None,
) -> List[PackageRecord]:
    """Return strict package records or raise one stable CLI error."""
    try:
        return collect_package_records_or_raise(root=root)
    except (TypeError, ValueError) as exc:
        raise CLIError(
            _format_cli_message(message_prefix, exc),
            exit_code=PACKAGE_METADATA_ERROR_EXIT_CODE,
            hint=hint,
        ) from exc


def resolve_package_records_or_raise(
    packages: Sequence[PackageRecord],
    selections: Sequence[str],
) -> List[PackageRecord]:
    """Return resolved package records or raise the original selection error."""
    return resolve_package_records(packages, list(selections))


def resolve_package_records_or_emit_check_error(
    title: str,
    packages: Sequence[PackageRecord],
    selections: Sequence[str],
) -> Optional[List[PackageRecord]]:
    """Return resolved package records or emit one stable selection error."""
    try:
        return resolve_package_records_or_raise(packages, selections)
    except ValueError as exc:
        emit_check_error(title, reason=str(exc))
        return None


def resolve_package_records_or_raise_cli_error(
    packages: Sequence[PackageRecord],
    selections: Sequence[str],
    *,
    message_prefix: Optional[str] = None,
    hint: Optional[str] = None,
) -> List[PackageRecord]:
    """Return resolved package records or raise one stable CLI error."""
    try:
        return resolve_package_records_or_raise(packages, selections)
    except ValueError as exc:
        raise CLIError(
            _format_cli_message(message_prefix, exc),
            exit_code=PACKAGE_METADATA_ERROR_EXIT_CODE,
            hint=hint,
        ) from exc


# ============================================================================
# Helpers
# ============================================================================


def _format_cli_message(message_prefix: Optional[str], exc: Exception) -> str:
    """Return one stable CLI error message."""
    message = str(exc)
    prefix = str(message_prefix or '').strip()
    if not prefix:
        return message
    return '{0}: {1}'.format(prefix, message)
