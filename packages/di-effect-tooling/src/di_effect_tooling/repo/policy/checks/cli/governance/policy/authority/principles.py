"""Validate tracked governance principle metadata."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.policy.metadata import collect_principle_coverage_issues
from di_effect_tooling.repo.policy.metadata import collect_principle_registry_issues
from di_effect_tooling.repo.policy.metadata import load_principles_payload
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate tracked governance principle metadata.', add_completion=False)


@app.command('registry')
def registry_command(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate principle registry structure."""
    return run_local_prepared_command(locals(), runner=_run_registry)


@app.command('coverage')
def coverage_command(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate principle coverage closure."""
    return run_local_prepared_command(locals(), runner=_run_coverage)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_registry(args: object) -> int:
    _ = args
    payload = load_principles_payload(repo_root())
    issues = collect_principle_registry_issues(payload)
    return emit_issue_check_outcome('Governance principle registry', issues=issues)


def _run_coverage(args: object) -> int:
    _ = args
    payload = load_principles_payload(repo_root())
    issues = collect_principle_coverage_issues(payload)
    return emit_issue_check_outcome('Governance principle coverage', issues=issues)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
