"""Validate changed-scope command guidance rules.

Responsibility: expose changed-scope guidance validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check governance changed-scope-guidance`` or
focused package CLI tests.
Boundary: CLI declaration only; inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.issue_check_apps import scoped_issue_check_app
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance import (
    collect_changed_scope_guidance_check_result,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance import get_check_hint

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CHECK = ScopedIssueCheck(
    title=CHECK_TITLE,
    collect_result=collect_changed_scope_guidance_check_result,
    hint_provider=get_check_hint,
)
app = scoped_issue_check_app(
    lambda: CLI_CHECK,
    help_text='Check changed-scope command guidance policy.',
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
