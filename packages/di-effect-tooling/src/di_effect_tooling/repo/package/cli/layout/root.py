"""Check package root-layout policy.

Responsibility: expose package root-layout validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI parsing and reporting only; root-layout scan logic lives in runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.package.layout.root import CHECK_TITLE
from di_effect_tooling.repo.package.layout.root import PACKAGE_ROOT_LAYOUT_HINT
from di_effect_tooling.repo.package.layout.root import collect_package_root_layout_issues
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_ERROR_EXIT_CODE = 2
_USAGE = build_command_plane_tool_text('repo.package.layout.root')
_DESCRIPTION = (
    'Reject forbidden package-root layout drift, including release-history files and '
    'same-name module/package shadow pairs.'
)
CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=lambda _root: collect_package_root_layout_issues(),
    resolve_root=repo_root,
    usage=_USAGE,
    description=_DESCRIPTION,
    hint=PACKAGE_ROOT_LAYOUT_HINT,
    error_exit_code=_ERROR_EXIT_CODE,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
