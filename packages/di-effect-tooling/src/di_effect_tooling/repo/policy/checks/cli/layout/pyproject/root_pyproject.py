"""Root pyproject contract CLI.

Responsibility: expose the repo-root host-env ``pyproject.toml`` contract as one package-owned
CLI surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: CLI binding only; contract issue collection lives in package policy helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.issue_check_apps import root_issue_check_app
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.layout.root_pyproject import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.layout.root_pyproject import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.layout.root_pyproject import (
    collect_root_pyproject_contract_issues,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Module State
# ============================================================================

CLI_CHECK: RootIssueCheck
app = root_issue_check_app(
    lambda: CLI_CHECK,
    help_text='Fail when the repo-root pyproject drifts from the host-env contract.',
)
CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_root_pyproject_contract_issues,
    hint=CHECK_HINT,
    success_detail='root pyproject keeps uv project mode disabled and mirrors canonical package version',
    resolve_root=repo_root,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
