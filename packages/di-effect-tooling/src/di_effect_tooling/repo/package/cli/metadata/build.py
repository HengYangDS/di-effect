"""Package build-target CLI.

Responsibility: expose package build-target validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI parsing and reporting only; build-target validation lives in package metadata build modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence

from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_emit_check_error
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.package.metadata.build.validation import (
    collect_package_build_target_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Package build targets'
_USAGE = build_command_plane_tool_text('repo.package.metadata.build')
_DESCRIPTION = 'Validate Hatch build targets in package pyproject.toml files.'

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path) -> Sequence[str]:
    packages = collect_package_records_or_emit_check_error(CHECK_TITLE, root=root)
    if packages is None:
        return []
    return collect_package_build_target_issues(root, packages)


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=_collect_issues,
    resolve_root=repo_root,
    usage=_USAGE,
    description=_DESCRIPTION,
    error_exit_code=PACKAGE_METADATA_ERROR_EXIT_CODE,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
