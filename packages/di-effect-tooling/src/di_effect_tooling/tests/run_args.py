"""Test-runner CLI argument contract.

Responsibility: define shared test-run option defaults and project them to Typer or argv.
Usage: Import option specs in test CLI modules and call append_run_tests_args from runners.
Boundary: Test-run option contracts only; filesystem and subprocess execution stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


@frozen
class TestRunOptionSpec:
    """One shared test-run CLI option."""

    attr: str
    flags: Tuple[str, ...]
    help: str

    def option(self, defaults: object) -> object:
        """Return this option as a Typer declaration using one defaults object."""
        return typer.Option(getattr(defaults, self.attr), *self.flags, help=self.help)

    @property
    def flag(self) -> str:
        """Return the canonical argv spelling for this option."""
        return self.flags[0]


def test_run_defaults(**overrides: object) -> RuntimeNamespace:
    """Return one RuntimeNamespace populated with shared test-run defaults."""
    values = dict(_COMMON_TEST_RUN_DEFAULTS)
    for key, value in overrides.items():
        values[str(key)] = value
    return RuntimeNamespace(**values)


def test_run_cli_options(defaults: object) -> RuntimeNamespace:
    """Return shared Typer option declarations for one test-run defaults object."""
    return RuntimeNamespace(**{spec.attr: spec.option(defaults) for spec in _CLI_OPTION_SPECS})


def append_run_tests_args(
    run_args: List[str],
    args: object,
    *,
    overrides: Optional[Mapping[str, object]] = None,
    pytest_args: Optional[Sequence[str]] = None,
) -> None:
    """Append test-runner CLI args based on the provided options."""
    _append_flags(run_args, args, overrides, _FLAG_OPTIONS)
    _append_values(run_args, args, overrides, _VALUE_OPTIONS)
    _append_optionals(run_args, args, overrides, _OPTIONAL_OPTIONS)

    if _get_value(args, overrides, 'allure'):
        run_args.append('--allure')
        _append_values(run_args, args, overrides, _ALLURE_VALUE_OPTIONS)
        _append_flags(run_args, args, overrides, _ALLURE_FLAG_OPTIONS)

    effective_pytest_args = _resolve_pytest_args(args, overrides, pytest_args)
    if effective_pytest_args:
        run_args.append('--pytest-args')
        run_args.extend(effective_pytest_args)


# ============================================================================
# Private Helpers
# ============================================================================


def _get_value(args: object, overrides: Optional[Mapping[str, object]], name: str) -> object:
    if overrides and name in overrides:
        return overrides[name]
    return getattr(args, name, None)


def _append_flags(
    run_args: List[str],
    args: object,
    overrides: Optional[Mapping[str, object]],
    options: Tuple[TestRunOptionSpec, ...],
) -> None:
    for spec in options:
        if _get_value(args, overrides, spec.attr):
            run_args.append(spec.flag)


def _append_values(
    run_args: List[str],
    args: object,
    overrides: Optional[Mapping[str, object]],
    options: Tuple[TestRunOptionSpec, ...],
) -> None:
    for spec in options:
        value = _get_value(args, overrides, spec.attr)
        if value:
            run_args.extend([spec.flag, str(value)])


def _append_optionals(
    run_args: List[str],
    args: object,
    overrides: Optional[Mapping[str, object]],
    options: Tuple[TestRunOptionSpec, ...],
) -> None:
    for spec in options:
        value = _get_value(args, overrides, spec.attr)
        if value is not None:
            run_args.extend([spec.flag, str(value)])


def _resolve_pytest_args(
    args: object,
    overrides: Optional[Mapping[str, object]],
    pytest_args: Optional[Sequence[str]],
) -> Optional[Sequence[str]]:
    if pytest_args is not None:
        return pytest_args
    value = _get_value(args, overrides, 'pytest_args')
    if not value:
        return None
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value]
    if isinstance(value, str):
        return [value]
    return [str(value)]


# ============================================================================
# Module State
# ============================================================================

_COMMON_TEST_RUN_DEFAULTS: Mapping[str, object] = {
    'pytest_args': None,
    'verbose_output': False,
    'skip_registry_sync': False,
    'allure': False,
    'allure_results_dir': None,
    'allure_report_dir': None,
    'allure_single_file': False,
    'report_dir': None,
    'report_name': None,
    'reports_dir': None,
    'no_report': False,
    'no_coverage': False,
    'coverage_json': None,
    'coverage_xml': None,
    'cov_fail_under': None,
    'cov_epsilon': None,
    'no_cov_fail': False,
    'junit_xml': None,
    'workers': None,
    'maxfail': None,
    'durations': None,
    'fast': False,
    'kernel_convergence_close_first': False,
    'env_file': None,
    'no_env_file': False,
    'basetemp': None,
    'evidence_dir': None,
    'evidence_tag': None,
}
PYTEST_ARGS = TestRunOptionSpec(
    'pytest_args',
    ('--pytest-args',),
    'Additional pytest args (repeatable).',
)
VERBOSE_OUTPUT = TestRunOptionSpec(
    'verbose_output',
    ('--verbose-output',),
    'Emit verbose output.',
)
SKIP_REGISTRY_SYNC = TestRunOptionSpec(
    'skip_registry_sync',
    ('--skip-registry-sync',),
    'Skip registry sync before tests.',
)
ALLURE = TestRunOptionSpec('allure', ('--allure',), 'Enable Allure results.')
ALLURE_RESULTS_DIR = TestRunOptionSpec(
    'allure_results_dir',
    ('--allure-results-dir',),
    'Allure results directory.',
)
ALLURE_REPORT_DIR = TestRunOptionSpec(
    'allure_report_dir',
    ('--allure-report-dir',),
    'Allure report directory.',
)
ALLURE_SINGLE_FILE = TestRunOptionSpec(
    'allure_single_file',
    ('--allure-single-file',),
    'Write Allure report to a single file.',
)
REPORT_DIR = TestRunOptionSpec('report_dir', ('--report-dir',), 'Report output directory.')
REPORT_NAME = TestRunOptionSpec('report_name', ('--report-name',), 'Report name prefix.')
REPORTS_DIR = TestRunOptionSpec('reports_dir', ('--reports-dir',), 'Reports output directory.')
NO_REPORT = TestRunOptionSpec('no_report', ('--no-report',), 'Disable report generation.')
NO_COVERAGE = TestRunOptionSpec('no_coverage', ('--no-coverage',), 'Disable coverage collection.')
COVERAGE_JSON = TestRunOptionSpec(
    'coverage_json',
    ('--coverage-json',),
    'Coverage JSON output path.',
)
COVERAGE_XML = TestRunOptionSpec(
    'coverage_xml',
    ('--coverage-xml',),
    'Coverage XML output path.',
)
COV_FAIL_UNDER = TestRunOptionSpec(
    'cov_fail_under',
    ('--cov-fail-under',),
    'Coverage fail-under threshold.',
)
COV_EPSILON = TestRunOptionSpec(
    'cov_epsilon',
    ('--cov-epsilon',),
    'Coverage epsilon tolerance for fail-under comparison.',
)
NO_COV_FAIL = TestRunOptionSpec(
    'no_cov_fail',
    ('--no-cov-fail',),
    'Do not fail on coverage shortfall.',
)
JUNIT_XML = TestRunOptionSpec('junit_xml', ('--junit-xml',), 'JUnit XML output path.')
WORKERS = TestRunOptionSpec('workers', ('--workers',), 'xdist worker count.')
MAXFAIL = TestRunOptionSpec('maxfail', ('--maxfail',), 'Fail after this many test failures.')
DURATIONS = TestRunOptionSpec('durations', ('--durations',), 'Report N slowest test durations.')
FAST = TestRunOptionSpec('fast', ('--fast',), 'Enable fast mode.')
KERNEL_CONVERGENCE_CLOSE_FIRST = TestRunOptionSpec(
    'kernel_convergence_close_first',
    ('--kernel-convergence-close-first',),
    'Run the canonical kernel-convergence close-first regression bundle (implies --fast).',
)
ENV_FILE = TestRunOptionSpec('env_file', ('--env-file',), 'Environment file path.')
NO_ENV_FILE = TestRunOptionSpec('no_env_file', ('--no-env-file',), 'Skip environment file loading.')
BASETEMP = TestRunOptionSpec('basetemp', ('--basetemp',), 'pytest --basetemp override.')
_CLI_OPTION_SPECS: Tuple[TestRunOptionSpec, ...] = (
    PYTEST_ARGS,
    VERBOSE_OUTPUT,
    SKIP_REGISTRY_SYNC,
    ALLURE,
    ALLURE_RESULTS_DIR,
    ALLURE_REPORT_DIR,
    ALLURE_SINGLE_FILE,
    REPORT_DIR,
    REPORT_NAME,
    REPORTS_DIR,
    NO_REPORT,
    NO_COVERAGE,
    COVERAGE_JSON,
    COVERAGE_XML,
    COV_FAIL_UNDER,
    COV_EPSILON,
    NO_COV_FAIL,
    JUNIT_XML,
    WORKERS,
    MAXFAIL,
    DURATIONS,
    FAST,
    KERNEL_CONVERGENCE_CLOSE_FIRST,
    ENV_FILE,
    NO_ENV_FILE,
    BASETEMP,
)
_FLAG_OPTIONS: Tuple[TestRunOptionSpec, ...] = (
    NO_ENV_FILE,
    SKIP_REGISTRY_SYNC,
    VERBOSE_OUTPUT,
    FAST,
    KERNEL_CONVERGENCE_CLOSE_FIRST,
    NO_COVERAGE,
    NO_COV_FAIL,
    NO_REPORT,
)
_VALUE_OPTIONS: Tuple[TestRunOptionSpec, ...] = (
    ENV_FILE,
    REPORT_DIR,
    REPORT_NAME,
)
_OPTIONAL_OPTIONS: Tuple[TestRunOptionSpec, ...] = (
    COV_FAIL_UNDER,
    COV_EPSILON,
    WORKERS,
    MAXFAIL,
    DURATIONS,
)
_ALLURE_VALUE_OPTIONS: Tuple[TestRunOptionSpec, ...] = (
    ALLURE_RESULTS_DIR,
    ALLURE_REPORT_DIR,
)
_ALLURE_FLAG_OPTIONS: Tuple[TestRunOptionSpec, ...] = (ALLURE_SINGLE_FILE,)
