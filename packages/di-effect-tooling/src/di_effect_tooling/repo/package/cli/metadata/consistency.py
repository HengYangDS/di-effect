"""Package metadata consistency CLI.

Responsibility: expose package metadata consistency validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI parsing and reporting only; metadata consistency logic lives in package consistency helpers.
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
from di_effect_tooling.repo.package.metadata.consistency.collection import (
    collect_package_metadata_consistency_issues,
)
from di_effect_tooling.repo.package.policy.topology.loading import load_package_topology_policy
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Package metadata consistency'
_USAGE = build_command_plane_tool_text('repo.package.metadata.consistency')
_DESCRIPTION = 'Validate canonical package metadata consistency across tracked packages.'

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path) -> Sequence[str]:
    topology_policy = load_package_topology_policy()
    package_records = collect_package_records_or_emit_check_error(CHECK_TITLE, root=root)
    if package_records is None:
        return []
    return collect_package_metadata_consistency_issues(package_records, topology_policy)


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
