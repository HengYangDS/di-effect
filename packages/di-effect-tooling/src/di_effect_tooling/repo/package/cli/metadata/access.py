"""Package metadata access CLI.

Responsibility: expose package metadata access auditing as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI parsing and reporting only; access-audit issue collection lives in package metadata access modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.package.metadata.access.audit import (
    collect_package_metadata_access_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Package metadata access'
_USAGE = build_command_plane_tool_text('repo.package.metadata.access')
_DESCRIPTION = (
    'Reject direct access to restricted package metadata APIs inside governed command surfaces.'
)
_ACCESS_HINT = (
    'replace direct package metadata access with repo-owned helpers such as '
    'di_effect_tooling.cli.metadata.package, '
    'di_effect_tooling.repo.requirements.groups.dev, '
    'di_effect_tooling.repo.requirements.groups.optional, '
    'di_effect_tooling.repo.policy.checks.quality.testing, or '
    'di_effect_tooling.repo.policy.checks.quality.ruff'
)
CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_package_metadata_access_issues,
    resolve_root=repo_root,
    usage=_USAGE,
    description=_DESCRIPTION,
    hint=_ACCESS_HINT,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
