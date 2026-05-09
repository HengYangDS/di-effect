"""Run tests impacted by git changes.

Responsibility: parse changed-scope test-selection inputs and delegate to shared runtime helpers.
Usage: invoke via ``di-effect test changed --working-tree-scope`` for local runs or
``di-effect test changed --base <ref> --head <ref>`` for explicit diff windows.
Boundary: CLI parsing and dispatch only; selection/runtime logic lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

import di_effect_tooling.tests.changed.runtime as runtime_support
import di_effect_tooling.tests.run_args as test_run_args
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.evidence.location import EVIDENCE_DIR_OPTION
from di_effect_tooling.evidence.location import EVIDENCE_TAG_OPTION
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULTS = test_run_args.test_run_defaults(
    base=None,
    head='HEAD',
    governance_facts_manifest=None,
    working_tree_scope=False,
    fallback='unit',
    include_integration=False,
    include_e2e=False,
    print_only=False,
)
_OPTIONS = test_run_args.test_run_cli_options(_DEFAULTS)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run tests impacted by git changes.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)


@app.command()
def run(
    ctx: typer.Context,
    base: Optional[str] = typer.Option(
        _DEFAULTS.base,
        '--base',
        help='Base git ref for diff.',
    ),
    head: str = typer.Option(
        _DEFAULTS.head,
        '--head',
        help='Head git ref for diff.',
    ),
    governance_facts_manifest: Optional[str] = typer.Option(
        _DEFAULTS.governance_facts_manifest,
        '--governance-facts-manifest',
        help='Canonical governance-facts manifest overriding git diff scope.',
    ),
    working_tree_scope: bool = typer.Option(
        _DEFAULTS.working_tree_scope,
        '--working-tree-scope',
        help='Use working tree / manifest changed files instead of base...head diff.',
    ),
    fallback: str = typer.Option(
        _DEFAULTS.fallback,
        '--fallback',
        help='Fallback selection: unit, tests, or none.',
    ),
    include_integration: bool = typer.Option(
        _DEFAULTS.include_integration,
        '--include-integration',
        help='Include integration tests when changes touch examples.',
    ),
    include_e2e: bool = typer.Option(
        _DEFAULTS.include_e2e,
        '--include-e2e',
        help='Include e2e tests when changes touch examples.',
    ),
    print_only: bool = typer.Option(
        _DEFAULTS.print_only,
        '--print-only',
        help='Only print selected tests.',
    ),
    pytest_args: Optional[List[str]] = _OPTIONS.pytest_args,
    fast: bool = _OPTIONS.fast,
    no_coverage: bool = _OPTIONS.no_coverage,
    cov_fail_under: Optional[float] = _OPTIONS.cov_fail_under,
    cov_epsilon: Optional[float] = _OPTIONS.cov_epsilon,
    no_cov_fail: bool = _OPTIONS.no_cov_fail,
    workers: Optional[int] = _OPTIONS.workers,
    maxfail: Optional[int] = _OPTIONS.maxfail,
    durations: Optional[int] = _OPTIONS.durations,
    env_file: Optional[str] = _OPTIONS.env_file,
    no_env_file: bool = _OPTIONS.no_env_file,
    skip_registry_sync: bool = _OPTIONS.skip_registry_sync,
    verbose_output: bool = _OPTIONS.verbose_output,
    report_dir: Optional[str] = _OPTIONS.report_dir,
    report_name: Optional[str] = _OPTIONS.report_name,
    no_report: bool = _OPTIONS.no_report,
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the changed-scope test-selection workflow."""
    _, remainder = runtime_support._split_passthrough_args(list(getattr(ctx, 'args', []) or []))
    return run_prepared_command(
        locals(),
        post_prepare=_validate_prepared_args,
        runner=runtime_support._run_changed_tests,
        runner_args=(remainder,),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_prepared_args(args: object) -> None:
    runtime_args = require_runtime_namespace(args)
    runtime_support._validate_fallback(namespace_optional_str(runtime_args, 'fallback') or '')
    validate_evidence_options(
        namespace_optional_str(runtime_args, 'evidence_dir'),
        namespace_optional_str(runtime_args, 'evidence_tag'),
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
