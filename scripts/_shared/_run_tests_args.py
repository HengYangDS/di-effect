"""Shared CLI argument assembly for run_tests wrappers."""

from typing import List
from typing import Optional
from typing import Sequence


def append_run_tests_args(
    run_args: List[str],
    *,
    no_env_file: bool = False,
    env_file: Optional[str] = None,
    skip_registry_sync: bool = False,
    verbose_output: bool = False,
    sync_ssot: bool = False,
    fast: bool = False,
    no_coverage: bool = False,
    no_cov_fail: bool = False,
    cov_fail_under: Optional[float] = None,
    workers: Optional[int] = None,
    maxfail: Optional[int] = None,
    durations: Optional[int] = None,
    report_dir: Optional[str] = None,
    report_name: Optional[str] = None,
    no_report: bool = False,
    allure: bool = False,
    allure_results_dir: Optional[str] = None,
    allure_report_dir: Optional[str] = None,
    allure_single_file: bool = False,
    pytest_args: Optional[Sequence[str]] = None,
) -> None:
    if no_env_file:
        run_args.append('--no-env-file')
    if env_file:
        run_args.extend(['--env-file', env_file])
    if skip_registry_sync:
        run_args.append('--skip-registry-sync')
    if verbose_output:
        run_args.append('--verbose-output')
    if sync_ssot:
        run_args.append('--sync-ssot')
    if fast:
        run_args.append('--fast')
    if no_coverage:
        run_args.append('--no-coverage')
    if no_cov_fail:
        run_args.append('--no-cov-fail')
    if cov_fail_under is not None:
        run_args.extend(['--cov-fail-under', str(cov_fail_under)])
    if workers is not None:
        run_args.extend(['--workers', str(workers)])
    if maxfail is not None:
        run_args.extend(['--maxfail', str(maxfail)])
    if durations is not None:
        run_args.extend(['--durations', str(durations)])
    if report_dir:
        run_args.extend(['--report-dir', report_dir])
    if report_name:
        run_args.extend(['--report-name', report_name])
    if no_report:
        run_args.append('--no-report')
    if allure:
        run_args.append('--allure')
        if allure_results_dir:
            run_args.extend(['--allure-results-dir', allure_results_dir])
        if allure_report_dir:
            run_args.extend(['--allure-report-dir', allure_report_dir])
        if allure_single_file:
            run_args.append('--allure-single-file')
    if pytest_args:
        run_args.append('--pytest-args')
        run_args.extend(pytest_args)
