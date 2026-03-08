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

run_timed_command = runner_helpers.run_timed_command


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
        command_runner=run_timed_command,
    )


_normalize_remainder = env_helpers._normalize_remainder
_normalize_root = env_helpers._normalize_root
_conda_root_from_exe = env_helpers._conda_root_from_exe
_conda_roots_from_env = env_helpers._conda_roots_from_env
_conda_roots_from_cmd = env_helpers._conda_roots_from_cmd
_get_conda_roots = env_helpers._get_conda_roots
_parse_envlist = env_helpers._parse_envlist
_load_tox_envlist = env_helpers._load_tox_envlist
_env_to_version = env_helpers._env_to_version
_parse_version_tuple = env_helpers._parse_version_tuple
_load_policy_range = env_helpers._load_policy_range
_read_requires_python = env_helpers._read_requires_python
_parse_requires_python_spec = env_helpers._parse_requires_python_spec
_resolve_supported_range = env_helpers._resolve_supported_range
_build_default_envlist = env_helpers._build_default_envlist
_is_supported_version = env_helpers._is_supported_version
_resolve_python = env_helpers._resolve_python
_build_windows_candidates = env_helpers._build_windows_candidates
_build_posix_candidates = env_helpers._build_posix_candidates
_build_candidates = env_helpers._build_candidates
_build_env_for_python = env_helpers._build_env_for_python
_explicit_python_map = env_helpers._explicit_python_map
_resolve_envlist = env_helpers._resolve_envlist
_build_matrix = env_helpers._build_matrix

_run_with_tee = runner_helpers._run_with_tee
_write_logs = runner_helpers._write_logs
_check_ssl_module = runner_helpers._check_ssl_module
_get_python_version = runner_helpers._get_python_version
_maybe_upgrade_pip = runner_helpers._maybe_upgrade_pip
_bootstrap_requirements = runner_helpers._bootstrap_requirements
_format_timestamp = runner_helpers._format_timestamp
_load_summary = runner_helpers._load_summary
_render_matrix_markdown = runner_helpers._render_matrix_markdown
_write_matrix_summary = runner_helpers._write_matrix_summary
_copy_matrix_summary = runner_helpers._copy_matrix_summary
_RunContext = runner_helpers._RunContext
_prepare_reports_root = runner_helpers._prepare_reports_root
_finalize_matrix = runner_helpers._finalize_matrix
_prepare_pytest_args = runner_helpers._prepare_pytest_args
_prepare_base_env = runner_helpers._prepare_base_env
_missing_python_entry = runner_helpers._missing_python_entry
_apply_env_defaults = runner_helpers._apply_env_defaults
_maybe_bootstrap_env = runner_helpers._maybe_bootstrap_env
_build_run_args = runner_helpers._build_run_args
_load_run_summary = runner_helpers._load_run_summary
_record_env_result = runner_helpers._record_env_result
_emit_matrix_summary = runner_helpers._emit_matrix_summary

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
