"""Test-layout CLI.

Responsibility: expose canonical test-tree layout validation as one package-owned CLI surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: CLI binding only; test-layout issue collection lives in package policy helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence

from di_effect_tooling.cli.reporting.checks.issue_check_apps import root_issue_check_app
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.policy.checks.surfaces.layout.tests import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.layout.tests import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.layout.tests import collect_test_layout_issues
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK: RootIssueCheck
app = root_issue_check_app(
    lambda: CLI_CHECK,
    help_text='Fail if tests are not organized under component subdirectories.',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _tests_dir_missing(root: Path) -> bool:
    return not (root / 'tests').exists()


def _collect_test_issues(root: Path) -> Sequence[str]:
    return collect_test_layout_issues(root) or ()


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=_collect_test_issues,
    hint=CHECK_HINT,
    skip_when=_tests_dir_missing,
    skip_reason='tests/ directory not found',
    resolve_root=repo_root,
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
