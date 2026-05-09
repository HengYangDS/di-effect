"""Config layout policy CLI.

Responsibility: expose `.config` layout validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check config layout`` from policy gates or focused checks.
Boundary: CLI binding only; issue collection lives in the layout policy check module.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.issue_check_apps import root_issue_check_app
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.policy.checks.surfaces.layout.config import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.layout.config import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.layout.config import collect_config_layout_issues
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK: RootIssueCheck
app = root_issue_check_app(
    lambda: CLI_CHECK,
    help_text='Validate tracked .config layout against the config-layout policy.',
)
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

main = typer_app_main(app)
