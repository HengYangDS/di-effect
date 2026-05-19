"""Package layout check command declarations.

Responsibility: expose package root and pkgdata layout checks.
Usage: invoked by command-plane package layout commands.
Boundary: CLI declarations only; package layout semantics stay in package layout modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_dispatch_main
from di_effect_tooling.repo.package.layout.payload.collection import (
    collect_package_data_layout_issues,
)
from di_effect_tooling.repo.package.layout.payload.collection import iter_package_records
from di_effect_tooling.repo.package.layout.payload.collection import resolve_manifest_package_dirs
from di_effect_tooling.repo.package.layout.root import CHECK_TITLE as ROOT_LAYOUT_TITLE
from di_effect_tooling.repo.package.layout.root import PACKAGE_ROOT_LAYOUT_HINT
from di_effect_tooling.repo.package.layout.root import collect_package_root_layout_issues
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

PKGDATA_TITLE = 'Package data layout'
PKGDATA_HINT = (
    'use packages/*/src/di_effect_*/pkgdata for packaged static files and '
    'keep business logic outside pkgdata'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_root_layout_issues(_root: Path) -> list[str]:
    return collect_package_root_layout_issues()


def _collect_pkgdata_issues(root: Path) -> list[str]:
    package_dirs = resolve_manifest_package_dirs(root)
    packages = (
        iter_package_records(root, package_dirs=package_dirs) if package_dirs is not None else None
    )
    return collect_package_data_layout_issues(root, packages=packages)


# ============================================================================
# Module State
# ============================================================================

ROOT_CHECK = RootIssueCheck(
    ROOT_LAYOUT_TITLE,
    collect_issues=_collect_root_layout_issues,
    resolve_root=repo_root,
    usage=build_command_plane_tool_text('repo.package.layout.root'),
    description=(
        'Reject forbidden package-root layout drift, including release-history files and '
        'same-name module/package shadow pairs.'
    ),
    hint=PACKAGE_ROOT_LAYOUT_HINT,
)
PKGDATA_CHECK = RootIssueCheck(
    PKGDATA_TITLE,
    collect_issues=_collect_pkgdata_issues,
    resolve_root=repo_root,
    usage=build_command_plane_tool_text('repo.package.layout.pkgdata'),
    description='Validate packaged static payload placement and pkgdata wheel coverage.',
    hint=PKGDATA_HINT,
    error_exit_code=PACKAGE_METADATA_ERROR_EXIT_CODE,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_dispatch_main(
    {
        'repo package layout root': ROOT_CHECK,
        'repo package layout pkgdata': PKGDATA_CHECK,
    }
)
