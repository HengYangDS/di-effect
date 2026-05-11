"""CLI package metadata helpers.

Responsibility: bridge strict package inventory helpers into stable CLI record-selection surfaces.
Usage: Use these helpers in command surfaces that depend on tracked package metadata.
Boundary: package inventory access plus CLI/check error translation only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.repo.package.inventory.loading import collect_package_records_strict
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.package.inventory.selection import resolve_package_records

# ============================================================================
# Types and Constants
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


def package_module_roots(packages: Sequence[PackageRecord]) -> Mapping[str, Path]:
    """Return existing package module roots keyed by import package name."""
    roots: Dict[str, Path] = {}
    for package in packages:
        module_name = str(getattr(package, 'module_name', '') or '').strip()
        module_path = getattr(package, 'module_path', None)
        if module_name and isinstance(module_path, Path) and module_path.exists():
            roots[module_name] = module_path.resolve()
    return roots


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
# Private Helpers
# ============================================================================


def _format_cli_message(message_prefix: Optional[str], exc: Exception) -> str:
    message = str(exc)
    prefix = str(message_prefix or '').strip()
    if not prefix:
        return message
    return f'{prefix}: {message}'
