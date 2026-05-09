"""Package deployment-contract CLI.

Responsibility: expose package deployment-contract validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI parsing and reporting only; deployment-contract validation lives in package metadata contracts.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.package.metadata.deployment.contracts import (
    collect_package_deployment_contract_issues,
)
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Package deployment contract'
_ERROR_EXIT_CODE = 2
_USAGE = build_command_plane_tool_text('repo.package.deployment-contract')
_DESCRIPTION = 'Validate canonical package build, install, and release contract surfaces.'
_HINT = (
    'keep package build/install/release surfaces aligned on '
    f'"{build_command_plane_tool_text("repo.package.build")}", '
    '"var/artifacts/packages/", and the repo-level '
    f'"{PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH}" surface; package roots must not keep '
    'local release logs and package READMEs must link both canonical release docs, '
    f'including the `{PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING}` release-doc block'
)
CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_package_deployment_contract_issues,
    resolve_root=repo_root,
    usage=_USAGE,
    description=_DESCRIPTION,
    hint=_HINT,
    error_exit_code=_ERROR_EXIT_CODE,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
