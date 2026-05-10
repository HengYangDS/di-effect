"""Config layout policy CLI.

Responsibility: expose `.config` layout validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check config layout`` from policy gates or focused checks.
Boundary: CLI binding only; issue collection lives in the layout policy check module.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.layout.config import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.layout.config import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.layout.config import collect_config_layout_issues
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK: RootIssueCheck
CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_config_layout_issues,
    hint=CHECK_HINT,
    issue_title='Config layout issues',
    resolve_root=repo_root,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
