"""Cross-platform default test-suite runner for di-effect."""

# ============================================================================
# Imports
# ============================================================================

import os
import platform
import re
import shlex
import shutil
import sys
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast
from xml.etree import ElementTree as StdlibElementTree

import di_effect_tooling.tests.run_args as test_run_args
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.evidence.assumptions import record_assumption
from di_effect_tooling.evidence.location import EVIDENCE_DIR_OPTION
from di_effect_tooling.evidence.location import EVIDENCE_TAG_OPTION
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.git.commands.refs import git_head_branch
from di_effect_tooling.git.commands.refs import git_head_sha
from di_effect_tooling.git.commands.refs import git_is_dirty
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.repo.env.assembly import ensure_duckdb_path
from di_effect_tooling.repo.env.assembly import load_runtime_env
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env.resolution import resolve_env_file_layers
from di_effect_tooling.repo.policy.checks.quality.testing import load_testing_policy
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_output
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_output
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.tests.suite.artifacts.reporting import configure_test_report
from di_effect_tooling.tests.suite.runtime.options import apply_env_cov_epsilon
from di_effect_tooling.tests.suite.runtime.options import apply_env_durations
from di_effect_tooling.tests.suite.runtime.options import apply_env_workers
from di_effect_tooling.tests.suite.runtime.options import apply_fast_mode
from di_effect_tooling.tests.suite.runtime.options import apply_selection_presets
from di_effect_tooling.tests.suite.runtime.options import normalize_paths
from di_effect_tooling.tests.suite.runtime.registry import run_registry_sync
from di_effect_tooling.workflow.execution.support.evidence import make_evidence_execute

# ============================================================================
# Types and Constants
# ============================================================================

try:
    from defusedxml import ElementTree as _DefusedElementTree
except ModuleNotFoundError:  # pragma: no cover - exercised in minimal tool environments
    _SafeElementTree = cast(Any, StdlibElementTree)
else:
    _SafeElementTree = cast(Any, _DefusedElementTree)
_DEFAULTS = test_run_args.test_run_defaults(
    allure_results_dir='var/reports/tests/allure-results',
    allure_report_dir='var/reports/tests/allure-report',
    report_dir='var/reports/tests',
    report_name='summary',
    coverage_json=None,
    coverage_xml=None,
    cov_epsilon=0.01,
    junit_xml=None,
    kernel_convergence_close_first=False,
    basetemp=None,
)
_OPTIONS = test_run_args.test_run_cli_options(_DEFAULTS)
_REPORT_ROOT_REL = Path('var') / 'reports' / 'tests'
_ADDOPTS_ENV = 'DI_EFFECT_TEST_ADDOPTS'
_ALLURE_ANALYTICS_ENV = 'ALLURE_NO_ANALYTICS'
_NATURAL_TOKEN_PATTERN = re.compile(r'(\d+)')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run di-effect tests.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)


@app.command()
def run(
    ctx: typer.Context,
    pytest_args: Optional[List[str]] = _OPTIONS.pytest_args,
    verbose_output: bool = _OPTIONS.verbose_output,
    skip_registry_sync: bool = _OPTIONS.skip_registry_sync,
    allure: bool = _OPTIONS.allure,
    allure_results_dir: str = _OPTIONS.allure_results_dir,
    allure_report_dir: str = _OPTIONS.allure_report_dir,
    allure_single_file: bool = _OPTIONS.allure_single_file,
    report_dir: str = _OPTIONS.report_dir,
    report_name: str = _OPTIONS.report_name,
    no_report: bool = _OPTIONS.no_report,
    no_coverage: bool = _OPTIONS.no_coverage,
    coverage_json: Optional[str] = _OPTIONS.coverage_json,
    coverage_xml: Optional[str] = _OPTIONS.coverage_xml,
    cov_fail_under: Optional[float] = _OPTIONS.cov_fail_under,
    cov_epsilon: float = _OPTIONS.cov_epsilon,
    no_cov_fail: bool = _OPTIONS.no_cov_fail,
    junit_xml: Optional[str] = _OPTIONS.junit_xml,
    workers: Optional[int] = _OPTIONS.workers,
    maxfail: Optional[int] = _OPTIONS.maxfail,
    durations: Optional[int] = _OPTIONS.durations,
    fast: bool = _OPTIONS.fast,
    kernel_convergence_close_first: bool = _OPTIONS.kernel_convergence_close_first,
    env_file: Optional[str] = _OPTIONS.env_file,
    no_env_file: bool = _OPTIONS.no_env_file,
    basetemp: Optional[str] = _OPTIONS.basetemp,
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the di-effect test suite with reporting hooks."""
    remainder = _normalize_remainder(list(getattr(ctx, 'args', []) or []))
    return run_local_prepared_command(
        locals(),
        post_prepare=_validate_evidence_options,
        runner=_run_test_suite,
        runner_args=(remainder,),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_remainder(raw_args: List[str]) -> List[str]:
    remainder = list(raw_args)
    if remainder and remainder[0] == 'run':
        remainder = remainder[1:]
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return remainder


def _run_command(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    return make_evidence_execute(evidence)(command, env, cwd)


def _validate_evidence_options(args: object) -> None:
    runtime_args = cast(RuntimeNamespace, args)
    validate_evidence_options(runtime_args.evidence_dir, runtime_args.evidence_tag)


def _prepare_report_env(args: RuntimeNamespace, env: dict, root: Path) -> Optional[Path]:
    report_root = configure_test_report(args, env, root)
    if args.allure:
        env['DI_EFFECT_ALLURE_RESULTS_DIR'] = args.allure_results_dir
        env['DI_EFFECT_ALLURE_REPORT_DIR'] = args.allure_report_dir
    os.environ.update(env)
    return report_root


def _run_pytest_suite(
    args: RuntimeNamespace,
    remainder: List[str],
    root: Path,
    env: dict,
    evidence: EvidenceSession,
    report_root: Optional[Path],
) -> int:
    pytest_args, artifacts = _build_pytest_args(args, remainder, root, report_root)
    if artifacts.get('junit_xml'):
        env['DI_EFFECT_JUNIT_XML'] = artifacts['junit_xml']
    if artifacts.get('coverage_xml'):
        env['DI_EFFECT_COVERAGE_XML'] = artifacts['coverage_xml']
    if artifacts.get('coverage_json'):
        env['DI_EFFECT_COVERAGE_JSON'] = artifacts['coverage_json']
    evidence.emit('Running pytest...')
    return _run_command([sys.executable, '-m', 'pytest', *pytest_args], env, root, evidence)


def _run_allure_suite(
    args: RuntimeNamespace,
    env: dict,
    root: Path,
    evidence: EvidenceSession,
) -> int:
    if not args.allure:
        return 0
    _prepare_allure_results(Path(args.allure_results_dir), Path(args.allure_report_dir), root)
    return _run_allure_report(
        args,
        env,
        root,
        evidence,
        command_runner=_run_command,
    )


def _resolve_allure_command(root: Path) -> Optional[List[str]]:
    env_command = _resolve_allure_command_from_env()
    if env_command is not None:
        return env_command
    which = find_executable('allure')
    if which:
        return [which]
    return _resolve_allure_command_from_tools(root)


def _resolve_allure_command_from_env() -> Optional[List[str]]:
    env_override = os.environ.get('ALLURE_BIN', '').strip()
    if not env_override:
        return None
    candidate = Path(env_override).expanduser()
    if candidate.exists() and candidate.is_file():
        return [str(candidate.resolve())]
    resolved_override = find_executable(env_override)
    if resolved_override:
        return [str(Path(resolved_override).resolve())]
    return None


def _resolve_allure_command_from_tools(root: Path) -> Optional[List[str]]:
    candidates = [
        (_natural_name_key(candidate.parent.parent.name), root_priority, candidate)
        for root_priority, tools_root in (
            (0, root / 'tools' / 'allure'),
            (1, root / 'var' / 'tools' / 'allure'),
        )
        for candidate in _allure_tool_candidates(tools_root)
    ]
    if not candidates:
        return None
    _version_key, _root_priority, candidate = max(candidates, key=lambda item: (item[0], item[1]))
    return [str(candidate)]


def _allure_tool_candidates(tools_root: Path) -> List[Path]:
    if not tools_root.exists():
        return []
    candidates: List[Path] = []
    for entry in sorted(tools_root.iterdir(), key=lambda path: _natural_name_key(path.name)):
        if not entry.is_dir():
            continue
        for name in _allure_executable_names():
            candidate = entry / 'bin' / name
            if candidate.exists():
                candidates.append(candidate)
                break
    return candidates


def _allure_executable_names() -> Tuple[str, str]:
    if platform.system() == 'Windows':
        return 'allure.bat', 'allure'
    return 'allure', 'allure.bat'


def _natural_name_key(name: str) -> List[Tuple[int, Any]]:
    return [
        (0, int(part)) if part.isdigit() else (1, part.lower())
        for part in _NATURAL_TOKEN_PATTERN.split(name)
        if part
    ]


def _write_allure_environment(results_dir: Path, root: Path) -> None:
    entries = {
        'python.version': sys.version.split()[0],
        'platform': platform.platform(),
        'os': platform.system(),
        'cwd': str(root),
    }
    branch = git_head_branch(root)
    if branch:
        entries['git.branch'] = branch
    commit = git_head_sha(root, short=True)
    if commit:
        entries['git.commit'] = commit
    dirty = git_is_dirty(root)
    if dirty is not None:
        entries['git.dirty'] = 'true' if dirty else 'false'
    payload = '\n'.join(f'{key}={value}' for key, value in entries.items()) + '\n'
    write_text_output(
        root,
        results_dir / 'environment.properties',
        payload,
        encoding='utf-8',
        newline='\n',
    )


def _write_allure_executor(results_dir: Path, root: Path) -> None:
    payload: Dict[str, Optional[str]] = {
        'name': os.environ.get('CI_JOB_NAME')
        or os.environ.get('USERNAME')
        or os.environ.get('USER')
        or 'local',
        'type': 'local' if not os.environ.get('CI') else 'ci',
        'buildName': os.environ.get('BUILD_NAME') or os.environ.get('GIT_BRANCH') or 'local',
        'buildOrder': os.environ.get('BUILD_NUMBER') or os.environ.get('GITHUB_RUN_NUMBER'),
        'url': os.environ.get('BUILD_URL') or os.environ.get('GITHUB_SERVER_URL'),
        'reportName': 'di-effect test report',
    }
    cleaned = {key: value for key, value in payload.items() if value}
    if not cleaned:
        return
    write_json_mapping_output(root, results_dir / 'executor.json', cleaned, ensure_parent=True)


def _copy_allure_categories(results_dir: Path, root: Path) -> None:
    source = root / 'tests' / 'allure_categories.json'
    if source.exists():
        shutil.copy2(str(source), str(results_dir / 'categories.json'))


def _copy_allure_history(results_dir: Path, report_dir: Path) -> None:
    history_src = report_dir / 'history'
    if not history_src.exists():
        return
    history_dst = results_dir / 'history'
    if history_dst.exists():
        shutil.rmtree(str(history_dst))
    shutil.copytree(str(history_src), str(history_dst))


def _prepare_allure_results(results_dir: Path, report_dir: Path, root: Path) -> None:
    results_dir.mkdir(parents=True, exist_ok=True)
    _write_allure_environment(results_dir, root)
    _write_allure_executor(results_dir, root)
    _copy_allure_categories(results_dir, root)
    _copy_allure_history(results_dir, report_dir)


def _run_allure_report(
    args: RuntimeNamespace,
    env: dict,
    root: Path,
    evidence: EvidenceSession,
    *,
    command_runner: Callable[[List[str], dict, Path, EvidenceSession], int],
) -> int:
    evidence.emit('Generating Allure report...')
    allure_cmd = _resolve_allure_command(root)
    if allure_cmd is None:
        evidence.emit(
            'ERROR: Allure CLI not found. Put `allure` on PATH, set ALLURE_BIN, or install the CLI.'
        )
        return 1
    allure_args = [
        *allure_cmd,
        'generate',
        args.allure_results_dir,
        '-o',
        args.allure_report_dir,
        '--clean',
    ]
    if args.allure_single_file:
        allure_args.append('--single-file')
    env.setdefault(_ALLURE_ANALYTICS_ENV, '1')
    exit_code = command_runner(allure_args, env, root, evidence)
    if exit_code != 0:
        return exit_code
    if not args.allure_single_file:
        evidence.emit(f'Open the report with: allure open {args.allure_report_dir}')
    return 0


def _load_cov_config(root: Path) -> Tuple[Optional[float], Optional[int]]:
    policy = load_testing_policy(root)
    return policy.coverage_fail_under, policy.coverage_precision


def _resolve_cov_fail_under(args: RuntimeNamespace, root: Path) -> Optional[float]:
    if args.cov_fail_under is not None:
        return float(args.cov_fail_under)
    fail_under, _ = _load_cov_config(root)
    return fail_under


def _resolve_cov_precision(root: Path) -> Optional[int]:
    _, precision = _load_cov_config(root)
    return precision


def _resolve_report_root(report_root: Optional[Path], root: Path) -> Path:
    return report_root if report_root is not None else root / _REPORT_ROOT_REL


def _resolve_coverage_xml_path(
    args: RuntimeNamespace,
    report_root: Optional[Path],
    root: Path,
) -> Path:
    if args.coverage_xml:
        return Path(args.coverage_xml)
    return _resolve_report_root(report_root, root) / 'coverage.xml'


def _read_coverage_percent(path: Path) -> Optional[float]:
    if not path.exists():
        return None
    try:
        root = _SafeElementTree.parse(path).getroot()
    except (_SafeElementTree.ParseError, OSError, ValueError):
        return None
    line_rate = root.attrib.get('line-rate')
    if line_rate is None:
        return None
    try:
        return float(line_rate) * 100.0
    except (TypeError, ValueError):
        return None


def _enforce_coverage_threshold(
    args: RuntimeNamespace,
    root: Path,
    report_root: Optional[Path],
    evidence: EvidenceSession,
) -> int:
    if args.no_coverage or args.no_cov_fail:
        return 0
    threshold = _resolve_cov_fail_under(args, root)
    if threshold is None:
        return 0
    coverage_xml = _resolve_coverage_xml_path(args, report_root, root)
    percent = _read_coverage_percent(coverage_xml)
    if percent is None:
        evidence.emit('ERROR: Coverage XML missing or invalid; cannot enforce fail-under.')
        return 1
    epsilon = float(args.cov_epsilon) if args.cov_epsilon is not None else 0.0
    precision = _resolve_cov_precision(root) or 2
    if percent + epsilon < threshold:
        evidence.emit(
            'FAIL Required test coverage of {threshold:.2f}% not reached. '
            'Total coverage: {percent:.{precision}f}% (epsilon={epsilon:.2f}%).'.format(
                threshold=threshold,
                percent=percent,
                precision=precision,
                epsilon=epsilon,
            )
        )
        return 1
    evidence.emit(
        'Required test coverage of {threshold:.2f}% reached. Total coverage: '
        '{percent:.{precision}f}% (epsilon={epsilon:.2f}%).'.format(
            threshold=threshold,
            percent=percent,
            precision=precision,
            epsilon=epsilon,
        )
    )
    return 0


def _load_suite_runtime_env(
    args: RuntimeNamespace,
    root: Path,
    env: dict,
    evidence: EvidenceSession,
) -> None:
    merged_env, env_file = load_runtime_env(
        root=root,
        base_env=env,
        env_file=args.env_file,
        no_env_file=bool(args.no_env_file),
        default_env_file=INTEGRATION_ENV_LOCAL_REL,
        require_existing_env_file=True,
        resolver=resolve_env_file_layers,
    )
    env.clear()
    env.update(merged_env)
    # Default test runs should not race on shared bytecode caches when xdist fans out
    # immediately after local edits. Explicit caller or env-layer overrides still win.
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    if args.no_env_file:
        return
    if env_file:
        ensure_duckdb_path(env, root)
        if args.verbose_output:
            evidence.emit(f'E2E env loaded from {env_file}')
        return
    record_assumption(
        evidence.evidence_dir,
        context='env file not found',
        decision='use environment variables only',
        alternatives=['explicit --env-file', '--no-env-file'],
        reason='continue tests without blocking on env file discovery',
        revisit=True,
    )


def _load_pytest_addopts(root: Path) -> Optional[str]:
    if _ADDOPTS_ENV in os.environ:
        return os.environ.get(_ADDOPTS_ENV)
    return load_testing_policy(root).pytest_addopts


def _has_addopts_override() -> bool:
    return _ADDOPTS_ENV in os.environ


def _strip_addopts(
    addopts: str,
    *,
    strip_cov: bool,
    strip_xdist: bool,
    strip_basetemp: bool,
) -> str:
    tokens = shlex.split(addopts)
    cleaned: List[str] = []
    skip_next = False
    for arg in tokens:
        if skip_next:
            skip_next = False
            continue
        if strip_cov and arg in ('--cov', '--cov-report'):
            skip_next = True
            continue
        if strip_cov and (arg.startswith(('--cov=', '--cov-report=')) or arg == '--cov-branch'):
            continue
        if strip_xdist and arg in ('-n', '--numprocesses', '--maxprocesses'):
            skip_next = True
            continue
        if strip_xdist and arg.startswith(('-n=', '--numprocesses=', '--maxprocesses=', '--dist=')):
            continue
        if strip_basetemp and arg == '--basetemp':
            skip_next = True
            continue
        if strip_basetemp and arg.startswith('--basetemp='):
            continue
        cleaned.append(arg)
    return ' '.join(shlex.quote(arg) for arg in cleaned)


def _base_pytest_args(args: RuntimeNamespace, remainder: List[str]) -> List[str]:
    pytest_args = list(args.pytest_args or [])
    if remainder:
        pytest_args.extend(remainder)
    if not any(arg.startswith('--import-mode') for arg in pytest_args):
        pytest_args = ['--import-mode=importlib', *pytest_args]
    return pytest_args


def _apply_addopts_overrides(
    args: RuntimeNamespace,
    root: Path,
    pytest_args: List[str],
) -> List[str]:
    strip_cov = args.no_coverage
    strip_xdist = args.workers is not None or args.allure
    strip_basetemp = True
    addopts = _load_pytest_addopts(root)
    if addopts is None:
        return pytest_args
    force_override = _has_addopts_override()
    if force_override and addopts == '':
        return ['-o', 'addopts=', *pytest_args]
    if not (strip_cov or strip_xdist or strip_basetemp):
        if force_override:
            return ['-o', f'addopts={addopts}', *pytest_args]
        return pytest_args
    cleaned = _strip_addopts(
        addopts,
        strip_cov=strip_cov,
        strip_xdist=strip_xdist,
        strip_basetemp=strip_basetemp,
    )
    if cleaned == addopts and not force_override:
        return pytest_args
    return ['-o', f'addopts={cleaned}', *pytest_args]


def _apply_basetemp(
    args: RuntimeNamespace,
    report_root: Path,
    pytest_args: List[str],
) -> List[str]:
    if args.basetemp is None and platform.system() == 'Windows':
        return pytest_args
    basetemp = (
        Path(args.basetemp) if args.basetemp else report_root / 'pytest-temp' / str(os.getpid())
    )
    basetemp.parent.mkdir(parents=True, exist_ok=True)
    return ['--basetemp', str(basetemp), *pytest_args]


def _apply_allure_pytest_args(args: RuntimeNamespace, pytest_args: List[str]) -> List[str]:
    if not args.allure:
        return pytest_args
    results_dir = Path(args.allure_results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    resolved = ['--alluredir', args.allure_results_dir, '--clean-alluredir', *pytest_args]
    resolved.extend(['-n', '0'])
    return resolved


def _apply_output_args(
    args: RuntimeNamespace,
    report_root: Path,
    pytest_args: List[str],
    *,
    artifacts: Dict[str, Optional[str]],
) -> None:
    junit_xml = str(args.junit_xml or report_root / 'junit.xml')
    coverage_json = None if args.no_coverage or not args.coverage_json else str(args.coverage_json)
    coverage_xml = (
        None if args.no_coverage else str(args.coverage_xml or report_root / 'coverage.xml')
    )
    outputs = (
        ('junit_xml', '--junitxml', junit_xml, junit_xml),
        (
            'coverage_json',
            '--cov-report',
            coverage_json,
            None if coverage_json is None else f'json:{coverage_json}',
        ),
        (
            'coverage_xml',
            '--cov-report',
            coverage_xml,
            None if coverage_xml is None else f'xml:{coverage_xml}',
        ),
    )
    for key, option, configured_path, option_value in outputs:
        if option_value is None:
            continue
        pytest_args.extend([option, option_value])
        artifacts[key] = str(configured_path)


def _apply_control_args(args: RuntimeNamespace, pytest_args: List[str]) -> None:
    controls = (
        (not args.no_coverage, ('--cov-fail-under', '0')),
        (args.workers is not None, ('-n', str(args.workers))),
        (args.maxfail is not None, ('--maxfail', str(args.maxfail))),
        (args.durations is not None, ('--durations', str(args.durations))),
        (args.no_coverage, ('--no-cov',)),
    )
    for enabled, tokens in controls:
        if enabled:
            pytest_args.extend(tokens)


def _build_pytest_args(
    args: RuntimeNamespace,
    remainder: List[str],
    root: Path,
    report_root: Optional[Path],
) -> Tuple[List[str], Dict[str, Optional[str]]]:
    pytest_args = _base_pytest_args(args, remainder)
    pytest_args = _apply_addopts_overrides(args, root, pytest_args)
    resolved_report_root = _resolve_report_root(report_root, root)
    pytest_args = _apply_basetemp(args, resolved_report_root, pytest_args)
    pytest_args = _apply_allure_pytest_args(args, pytest_args)
    artifacts: Dict[str, Optional[str]] = {
        'junit_xml': None,
        'coverage_xml': None,
        'coverage_json': None,
    }
    _apply_output_args(args, resolved_report_root, pytest_args, artifacts=artifacts)
    _apply_control_args(args, pytest_args)
    return pytest_args, artifacts


def _run_test_suite(args: RuntimeNamespace, remainder: List[str]) -> int:
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='run-tests.log',
        metadata={'tool': 'test.run'},
    )
    exit_code = 0
    apply_selection_presets(args, root)
    apply_fast_mode(args)
    apply_env_workers(args, evidence)
    apply_env_durations(args, evidence)
    apply_env_cov_epsilon(args, evidence)
    normalize_paths(args, root)
    env = apply_pythonpath()
    env.setdefault('DI_EFFECT_RESOURCE_STRICT', '1')
    _load_suite_runtime_env(args, root, env, evidence)
    report_root = _prepare_report_env(args, env, root)

    try:
        if args.verbose_output:
            evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')
        if not args.skip_registry_sync:
            exit_code = run_registry_sync(env, root, evidence)
            if exit_code != 0:
                return exit_code
        pytest_exit_code = _run_pytest_suite(args, remainder, root, env, evidence, report_root)
        if pytest_exit_code != 0:
            exit_code = pytest_exit_code
        else:
            coverage_exit_code = _enforce_coverage_threshold(args, root, report_root, evidence)
            if coverage_exit_code != 0:
                exit_code = coverage_exit_code
        allure_exit_code = _run_allure_suite(args, env, root, evidence)
        if exit_code == 0 and allure_exit_code != 0:
            exit_code = allure_exit_code
        return exit_code
    finally:
        finalize_evidence_run(
            evidence,
            'tests',
            exit_code=exit_code,
            extra={'report_dir': str(report_root) if report_root else None},
        )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
