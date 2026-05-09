"""Check package pkgdata layout policy.

Responsibility: expose package payload-layout validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI parsing and reporting only; package scan logic lives in payload runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.package.layout.payload.collection import (
    collect_package_data_layout_issues,
)
from di_effect_tooling.repo.package.layout.payload.collection import iter_package_records
from di_effect_tooling.repo.package.layout.payload.collection import resolve_manifest_package_dirs
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Package data layout'
_USAGE = build_command_plane_tool_text('repo.package.layout.pkgdata')
_DESCRIPTION = 'Validate packaged static payload placement and pkgdata wheel coverage.'
_HINT = (
    'use packages/*/src/di_effect_*/pkgdata for packaged static files and '
    'keep business logic outside pkgdata'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path) -> List[str]:
    package_dirs = resolve_manifest_package_dirs(root)
    packages = (
        iter_package_records(root, package_dirs=package_dirs) if package_dirs is not None else None
    )
    return collect_package_data_layout_issues(root, packages=packages)


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=_collect_issues,
    resolve_root=repo_root,
    usage=_USAGE,
    description=_DESCRIPTION,
    hint=_HINT,
    error_exit_code=PACKAGE_METADATA_ERROR_EXIT_CODE,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
