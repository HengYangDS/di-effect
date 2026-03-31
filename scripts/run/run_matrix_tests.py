"""Run test matrix across multiple Python versions."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.process.commands import TimedCommandResult
from scripts.run import matrix_tests_env as env_helpers
from scripts.run import matrix_tests_runner as runner_helpers

# ============================================================================
# Config
# ============================================================================

_DEFAULTS = SimpleNamespace(
    python36=None,
    python37=None,
    python38=None,
    python39=None,
    python310=None,
    python311=None,
    python312=None,
    python313=None,
    envlist=None,
    pytest_args=None,
    verbose_output=False,
    skip_registry_sync=False,
    allure=False,
    reports_dir='var/reports/tests/matrix',
    allure_single_file=False,
    stop_on_failure=False,
    continue_on_missing=False,
    no_coverage=False,
    workers=None,
    maxfail=None,
    durations=None,
    fast=False,
    cov_fail_under=None,
    cov_epsilon=None,
    no_cov_fail=False,
    env_file=None,
    no_env_file=False,
    bootstrap=True,
    _bootstrap_requirements='.config/requirements/requirements-dev.txt',
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run di-effect tests across a Python matrix.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)

PYTEST_ARGS_OPTION = typer.Option(
    _DEFAULTS.pytest_args,
    '--pytest-args',
    help='Additional pytest args (repeatable).',
)


@app.command()
def run(  # noqa: PLR0913 - CLI options surface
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
    pytest_args: Optional[List[str]] = PYTEST_ARGS_OPTION,
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    skip_registry_sync: bool = typer.Option(
        _DEFAULTS.skip_registry_sync,
        '--skip-registry-sync',
        help='Skip registry sync before tests.',
    ),
    allure: bool = typer.Option(
        _DEFAULTS.allure,
        '--allure',
        help='Enable Allure reports.',
    ),
    reports_dir: str = typer.Option(
        _DEFAULTS.reports_dir,
        '--reports-dir',
        help='Reports output directory.',
    ),
    allure_single_file: bool = typer.Option(
        _DEFAULTS.allure_single_file,
        '--allure-single-file',
        help='Write Allure report to a single file.',
    ),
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
    no_coverage: bool = typer.Option(
        _DEFAULTS.no_coverage,
        '--no-coverage',
        help='Disable coverage collection.',
    ),
    workers: Optional[int] = typer.Option(
        _DEFAULTS.workers,
        '--workers',
        help='xdist worker count.',
    ),
    maxfail: Optional[int] = typer.Option(
        _DEFAULTS.maxfail,
        '--maxfail',
        help='Fail after this many failures.',
    ),
    durations: Optional[int] = typer.Option(
        _DEFAULTS.durations,
        '--durations',
        help='Report N slowest test durations.',
    ),
    fast: bool = typer.Option(
        _DEFAULTS.fast,
        '--fast',
        help='Enable fast mode.',
    ),
    cov_fail_under: Optional[float] = typer.Option(
        _DEFAULTS.cov_fail_under,
        '--cov-fail-under',
        help='Coverage fail-under threshold.',
    ),
    cov_epsilon: Optional[float] = typer.Option(
        _DEFAULTS.cov_epsilon,
        '--cov-epsilon',
        help='Coverage epsilon tolerance for fail-under comparison.',
    ),
    no_cov_fail: bool = typer.Option(
        _DEFAULTS.no_cov_fail,
        '--no-cov-fail',
        help='Do not fail on coverage shortfall.',
    ),
    env_file: Optional[str] = typer.Option(
        _DEFAULTS.env_file,
        '--env-file',
        help='Environment file path.',
    ),
    no_env_file: bool = typer.Option(
        _DEFAULTS.no_env_file,
        '--no-env-file',
        help='Skip environment file loading.',
    ),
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
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the test matrix across configured Python versions."""
    remainder = env_helpers._normalize_remainder(list(ctx.args))
    args = SimpleNamespace(
        python36=python36,
        python37=python37,
        python38=python38,
        python39=python39,
        python310=python310,
        python311=python311,
        python312=python312,
        python313=python313,
        envlist=envlist,
        pytest_args=pytest_args,
        verbose_output=verbose_output,
        skip_registry_sync=skip_registry_sync,
        allure=allure,
        reports_dir=reports_dir,
        allure_single_file=allure_single_file,
        stop_on_failure=stop_on_failure,
        continue_on_missing=continue_on_missing,
        no_coverage=no_coverage,
        workers=workers,
        maxfail=maxfail,
        durations=durations,
        fast=fast,
        cov_fail_under=cov_fail_under,
        cov_epsilon=cov_epsilon,
        no_cov_fail=no_cov_fail,
        env_file=env_file,
        no_env_file=no_env_file,
        bootstrap=bootstrap,
        _bootstrap_requirements=_bootstrap_requirements,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    return _run(args, remainder)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, remainder: List[str]) -> int:
    """Run matrix execution flow."""
    return runner_helpers._run_matrix(args, remainder)


def _append_log_message(
    log_path: Path,
    message: str,
    *,
    mode: str = 'a',
    evidence: Optional[object] = None,
) -> None:
    """Compatibility wrapper for log appends."""
    runner_helpers._append_log_message(log_path, message, mode=mode, evidence=evidence)


def _run_timed_probe(
    command: List[str],
    *,
    env: Dict[str, str],
    cwd: Path,
    log_path: Path,
    error_prefix: str,
    evidence: Optional[object] = None,
) -> Optional[TimedCommandResult]:
    """Compatibility wrapper for timed probe."""
    return runner_helpers._run_timed_probe(
        command,
        env=env,
        cwd=cwd,
        log_path=log_path,
        error_prefix=error_prefix,
        evidence=evidence,
        command_runner=runner_helpers.run_timed_command,
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
