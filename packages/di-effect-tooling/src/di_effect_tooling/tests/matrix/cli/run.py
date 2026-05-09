"""Run di-effect tests across a Python matrix."""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

import di_effect_tooling.tests.matrix.discovery as discovery_helpers
import di_effect_tooling.tests.matrix.execution as execution_helpers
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

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULTS = test_run_args.test_run_defaults(
    python36=None,
    python37=None,
    python38=None,
    python39=None,
    python310=None,
    python311=None,
    python312=None,
    python313=None,
    envlist=None,
    reports_dir='var/reports/tests/matrix',
    stop_on_failure=False,
    continue_on_missing=False,
    bootstrap=True,
    _bootstrap_requirements='.config/requirements/requirements-dev.txt',
)
_OPTIONS = test_run_args.test_run_cli_options(_DEFAULTS)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run di-effect tests across a Python matrix.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)


@app.command()
def run(
    ctx: typer.Context,
    python36: Optional[str] = typer.Option(
        _DEFAULTS.python36,
        '--python36',
        help='Python 3.6 executable path.',
    ),
    python37: Optional[str] = typer.Option(
        _DEFAULTS.python37,
        '--python37',
        help='Python 3.7 executable path.',
    ),
    python38: Optional[str] = typer.Option(
        _DEFAULTS.python38,
        '--python38',
        help='Python 3.8 executable path.',
    ),
    python39: Optional[str] = typer.Option(
        _DEFAULTS.python39,
        '--python39',
        help='Python 3.9 executable path.',
    ),
    python310: Optional[str] = typer.Option(
        _DEFAULTS.python310,
        '--python310',
        help='Python 3.10 executable path.',
    ),
    python311: Optional[str] = typer.Option(
        _DEFAULTS.python311,
        '--python311',
        help='Python 3.11 executable path.',
    ),
    python312: Optional[str] = typer.Option(
        _DEFAULTS.python312,
        '--python312',
        help='Python 3.12 executable path.',
    ),
    python313: Optional[str] = typer.Option(
        _DEFAULTS.python313,
        '--python313',
        help='Python 3.13 executable path.',
    ),
    envlist: Optional[str] = typer.Option(
        _DEFAULTS.envlist,
        '--envlist',
        help='Comma/space-separated tox env list.',
    ),
    pytest_args: Optional[List[str]] = _OPTIONS.pytest_args,
    verbose_output: bool = _OPTIONS.verbose_output,
    skip_registry_sync: bool = _OPTIONS.skip_registry_sync,
    allure: bool = _OPTIONS.allure,
    reports_dir: str = _OPTIONS.reports_dir,
    allure_single_file: bool = _OPTIONS.allure_single_file,
    stop_on_failure: bool = typer.Option(
        _DEFAULTS.stop_on_failure,
        '--stop-on-failure',
        help='Stop matrix on first failure.',
    ),
    continue_on_missing: bool = typer.Option(
        _DEFAULTS.continue_on_missing,
        '--continue-on-missing',
        help='Continue when a Python interpreter is missing.',
    ),
    no_coverage: bool = _OPTIONS.no_coverage,
    workers: Optional[int] = _OPTIONS.workers,
    maxfail: Optional[int] = _OPTIONS.maxfail,
    durations: Optional[int] = _OPTIONS.durations,
    fast: bool = _OPTIONS.fast,
    cov_fail_under: Optional[float] = _OPTIONS.cov_fail_under,
    cov_epsilon: Optional[float] = _OPTIONS.cov_epsilon,
    no_cov_fail: bool = _OPTIONS.no_cov_fail,
    env_file: Optional[str] = _OPTIONS.env_file,
    no_env_file: bool = _OPTIONS.no_env_file,
    bootstrap: bool = typer.Option(
        _DEFAULTS.bootstrap,
        '--bootstrap/--no-bootstrap',
        help='Bootstrap env before running.',
    ),
    _bootstrap_requirements: str = typer.Option(
        _DEFAULTS._bootstrap_requirements,
        '--bootstrap-requirements',
        help='Requirements file for bootstrap.',
    ),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the test matrix across configured Python versions."""
    remainder = discovery_helpers._normalize_remainder(list(getattr(ctx, 'args', []) or []))
    return run_prepared_command(
        locals(),
        post_prepare=lambda args: validate_evidence_options(
            namespace_optional_str(args, 'evidence_dir'),
            namespace_optional_str(args, 'evidence_tag'),
        ),
        runner=execution_helpers._run_matrix,
        runner_args=(remainder,),
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
