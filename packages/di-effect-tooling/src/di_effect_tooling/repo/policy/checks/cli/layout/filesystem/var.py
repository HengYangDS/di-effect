"""Var-layout CLI.

Responsibility: expose canonical ``var/`` layout validation as one package-owned CLI surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: CLI binding only; var-layout issue collection lives in package policy helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence

from di_effect_tooling.cli.reporting.checks.issue_check_apps import root_issue_check_app
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.layout.dirnames import VAR_DIRNAME
from di_effect_tooling.repo.policy.checks.surfaces.layout.var import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.layout.var import collect_var_layout_issues
from di_effect_tooling.repo.policy.checks.surfaces.layout.var import render_var_layout_failure_hint
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK: RootIssueCheck
app = root_issue_check_app(
    lambda: CLI_CHECK,
    help_text='Fail if var/ contains non-canonical top-level entries or unregistered artifact buckets.',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _var_dir_missing(root: Path) -> bool:
    return not (root / VAR_DIRNAME).exists()


def _hint_for_var_issues(_root: Path, issues: Sequence[str]) -> str:
    return render_var_layout_failure_hint(list(issues))


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_var_layout_issues,
    hint_from_issues=_hint_for_var_issues,
    issue_title='Unexpected entries',
    skip_when=_var_dir_missing,
    skip_reason='var/ directory not found',
    resolve_root=repo_root,
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
