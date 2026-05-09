"""Repo-root layout CLI.

Responsibility: expose canonical repository root-layout validation as one package-owned CLI surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: CLI binding only; root-layout issue collection lives in package policy helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.issue_check_apps import root_issue_check_app
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.policy.checks.surfaces.layout.repo_root import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.layout.repo_root import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.layout.repo_root import (
    collect_repo_root_layout_issues,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK: RootIssueCheck
app = root_issue_check_app(
    lambda: CLI_CHECK,
    help_text='Fail if git-visible repo-root entries drift outside the approved layout policy.',
)
CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_repo_root_layout_issues,
    hint=CHECK_HINT,
    issue_title='Unexpected entries',
    resolve_root=repo_root,
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
