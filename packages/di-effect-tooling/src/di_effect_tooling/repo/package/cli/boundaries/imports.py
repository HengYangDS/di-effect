"""Check package import-contract policy.

Responsibility: expose package import-contract validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI parsing, cache orchestration, and reporting only; import scan logic lives in package runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Optional
from typing import Sequence

import di_effect_tooling.repo.package.boundaries.imports.cache_inputs as package_import_contracts_cache_inputs
import di_effect_tooling.repo.package.cli.boundaries.imports_support.selection as imports_selection_module
import di_effect_tooling.repo.policy.contracts.imports.packages as package_import_contracts_policy
from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_positional_check_cli
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.repo.package.boundaries.imports.evaluation import (
    collect_package_import_contract_summary,
)
from di_effect_tooling.repo.package.boundaries.imports.rendering import missing_contract_issues
from di_effect_tooling.repo.package.boundaries.imports.rendering import unused_dependency_notice
from di_effect_tooling.repo.package.boundaries.imports.rendering import violation_issues
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = package_import_contracts_cache_inputs.CACHE_ENV
CACHE_PATH_ENV = package_import_contracts_cache_inputs.CACHE_PATH_ENV
CACHE_VERSION = package_import_contracts_cache_inputs.CACHE_VERSION
DEFAULT_CACHE_PATH = package_import_contracts_cache_inputs.DEFAULT_CACHE_PATH
CHECK_TITLE = 'Package import contract'
_USAGE = build_command_plane_tool_text(
    'repo.check.boundaries.package-imports',
    '[PATH ...]',
)
_DESCRIPTION = 'Validate internal package imports for the whole repo or one changed package scope.'
_CANONICAL_ENTRYPOINT_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/boundaries/imports.py'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_package_records(root: Path, requested_paths: Sequence[str]) -> Sequence[PackageRecord]:
    return imports_selection_module.resolve_package_records(
        root,
        requested_paths,
        collect_package_records=collect_package_records_or_raise,
        resolve_selected_package_records=package_import_contracts_policy.resolve_selected_package_records,
    )


def _resolve_entrypoint_path(root: Path, entrypoint_path: Optional[Path]) -> Path:
    if entrypoint_path is not None:
        return entrypoint_path
    return root / _CANONICAL_ENTRYPOINT_PATH


def _run_package_import_contract_check(
    package_records: Sequence[PackageRecord],
    *,
    root: Path,
) -> int:
    try:
        summary = collect_package_import_contract_summary(package_records, root=root)
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        emit_check_error(CHECK_TITLE, reason=str(exc))
        return PACKAGE_METADATA_ERROR_EXIT_CODE

    issues = (
        missing_contract_issues(summary.missing_contracts)
        if summary.missing_contracts
        else violation_issues(summary.violations)
    )
    if issues:
        return emit_issue_check_outcome(CHECK_TITLE, issues=issues)

    notice = unused_dependency_notice(summary.unused_dependencies)
    if notice:
        emit_check_notice(CHECK_TITLE, notice=notice)
    return emit_issue_check_outcome(CHECK_TITLE, issues=())


def _run(requested_paths: Sequence[str], *, entrypoint_path: Optional[Path]) -> int:
    root = repo_root()
    resolved_entrypoint_path = _resolve_entrypoint_path(root, entrypoint_path)
    try:
        package_records = _resolve_package_records(root, requested_paths)
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        emit_check_error(CHECK_TITLE, reason=str(exc))
        return PACKAGE_METADATA_ERROR_EXIT_CODE

    package_dirs = [package.directory for package in package_records]
    cache_key = package_import_contracts_policy.cache_key(package_dirs)
    return run_fingerprint_check(
        title=CHECK_TITLE,
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=cache_key,
        fingerprint_provider=lambda: package_import_contracts_policy.compute_fingerprint(
            root,
            package_dirs,
            script_path=resolved_entrypoint_path,
        ),
        run_check=lambda _cache_state: _run_package_import_contract_check(
            package_records,
            root=root,
        ),
    )


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    entrypoint_path: Optional[Path] = None,
) -> int:
    """CLI entrypoint."""
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    return run_positional_check_cli(
        CHECK_TITLE,
        raw_argv,
        usage=_USAGE,
        description=_DESCRIPTION,
        run_check=lambda requested_paths: _run(
            requested_paths,
            entrypoint_path=entrypoint_path,
        ),
    )
