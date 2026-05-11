"""Docs auto-optimization CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.automation.optimize.control import run_auto_optimization
from di_effect_tooling.docs.automation.optimize.options import resolve_auto_optimization_options
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_REPORT_PATH = DOCS_ARTIFACTS.auto_optimize_report_json

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(None, help='Markdown files/directories to optimize.')

app = typer.Typer(
    help='Discover and auto-apply documentation optimization opportunities.', add_completion=False
)


@app.command(help='Run the docs auto optimization cycle.')
def run(  # noqa: PLR0913
    ctx: typer.Context,
    apply: bool = typer.Option(True, '--apply/--detect-only'),
    checks: bool = typer.Option(True, '--checks/--no-checks'),
    lint_checks: bool = typer.Option(True, '--lint-checks/--no-lint-checks'),
    optimize_markdown: bool = typer.Option(True, '--optimize-markdown/--skip-markdown'),
    optimize_mermaid: bool = typer.Option(True, '--optimize-mermaid/--skip-mermaid'),
    run_workflow: bool = typer.Option(True, '--run-workflow/--skip-workflow'),
    workflow_skip_likec4: bool = typer.Option(
        True, '--workflow-skip-likec4/--workflow-with-likec4'
    ),
    compare_cache: bool = typer.Option(True, '--compare-cache/--no-compare-cache'),
    max_warnings: int = typer.Option(0, '--max-warnings', min=0),
    max_workflow_seconds: Optional[float] = typer.Option(None, '--max-workflow-seconds', min=0.0),
    base: Optional[str] = typer.Option(None, '--base'),
    head: Optional[str] = typer.Option(None, '--head'),
    fallback_full_scope: bool = typer.Option(
        False, '--fallback-full-scope/--no-fallback-full-scope'
    ),
    fail_on_unfixed: bool = typer.Option(False, '--fail-on-unfixed/--allow-unfixed'),
    report_path: str = typer.Option(DEFAULT_REPORT_PATH, '--report-path'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run the docs auto optimization cycle."""
    args = prepare_cli_args(
        ctx,
        apply=apply,
        checks=checks,
        lint_checks=lint_checks,
        optimize_markdown=optimize_markdown,
        optimize_mermaid=optimize_mermaid,
        run_workflow=run_workflow,
        workflow_skip_likec4=workflow_skip_likec4,
        compare_cache=compare_cache,
        max_warnings=max_warnings,
        max_workflow_seconds=max_workflow_seconds,
        base=base,
        head=head,
        fallback_full_scope=fallback_full_scope,
        fail_on_unfixed=fail_on_unfixed,
        report_path=report_path,
        paths=paths,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: DynamicValue) -> int:
    options = resolve_auto_optimization_options(args)
    summary = run_auto_optimization(repo_root(), options=options)
    for message in string_sequence(summary.get('messages')):
        emit_line(message)
    return int_value(summary.get('exit_code'), default=0)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
