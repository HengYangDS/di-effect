"""Githook layout CLI.

Responsibility: expose canonical ``.githooks`` layout validation as one package-owned CLI surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: CLI binding only; layout issue collection lives in package policy helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import BASE_SCAN_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import HEAD_SCAN_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import changed_only_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.policy.checks.surfaces.layout.githooks import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.layout.githooks import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.layout.githooks import (
    collect_githook_layout_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.layout.githooks import (
    resolve_changed_githook_layout_targets,
)
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check `.githooks` layout shells and executable-surface boundaries.',
    add_completion=False,
)

CHANGED_ONLY_OPTION = changed_only_option('Check only changed `.githooks` Python layout targets.')

BASE_OPTION = BASE_SCAN_OPTION

HEAD_OPTION = HEAD_SCAN_OPTION


@app.command()
def run(
    ctx: typer.Context,
    changed_only: bool = CHANGED_ONLY_OPTION,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Check `.githooks` layout shells and executable-surface boundaries."""
    return run_local_prepared_command(locals(), runner=_run_githook_layout_check)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_githook_layout_check(args: RuntimeNamespace) -> int:
    root = repo_root()
    targets: Optional[List] = None
    if namespace_bool(args, 'changed_only'):
        targets = resolve_changed_githook_layout_targets(
            root,
            base=namespace_optional_str(args, 'base'),
            head=namespace_optional_str(args, 'head'),
        )
        if targets is None:
            emit_check_notice(
                CHECK_TITLE,
                notice='unable to resolve git diff; falling back to full scan',
            )
            targets = None
        elif targets == []:
            emit_check_skip(CHECK_TITLE, reason='no changed .githooks Python layout targets')
            return 0
    issues = collect_githook_layout_issues(root, target_files=targets)
    return emit_issue_check_outcome(CHECK_TITLE, issues=issues, hint=CHECK_HINT)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
