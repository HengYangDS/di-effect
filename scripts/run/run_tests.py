"""Cross-platform test runner for di-effect."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import platform
import shlex
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.pathlib import unlink_missing_ok
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.git.commands import git_head_branch
from di_effect_tooling.git.commands import git_head_sha
from di_effect_tooling.git.commands import git_is_dirty
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env import ensure_duckdb_path
from di_effect_tooling.repo.env import load_runtime_env
from di_effect_tooling.repo.env import resolve_env_file_layers
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_steps_serial

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_ADDOPTS_ENV = 'DI_EFFECT_TEST_ADDOPTS'
_REPORT_DIR_FALLBACK_REL = Path('var') / 'tmp' / 'reports' / 'tests'

_DEFAULTS = SimpleNamespace(
    pytest_args=None,
    verbose_output=False,
    skip_registry_sync=False,
    allure=False,
    allure_results_dir='var/reports/tests/allure-results',
    allure_report_dir='var/reports/tests/allure-report',
    allure_single_file=False,
    report_dir='var/reports/tests',
    report_name='summary',
    no_report=False,
    no_coverage=False,
    coverage_json=None,
    coverage_xml=None,
    cov_fail_under=None,
    cov_epsilon=0.01,
    no_cov_fail=False,
    junit_xml=None,
    workers=None,
    maxfail=None,
    durations=None,
    fast=False,
    env_file=None,
    no_env_file=False,
    basetemp=None,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run di-effect tests.',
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
        help='Enable Allure results.',
    ),
    allure_results_dir: str = typer.Option(
        _DEFAULTS.allure_results_dir,
        '--allure-results-dir',
        help='Allure results directory.',
    ),
    allure_report_dir: str = typer.Option(
        _DEFAULTS.allure_report_dir,
        '--allure-report-dir',
        help='Allure report directory.',
    ),
    allure_single_file: bool = typer.Option(
        _DEFAULTS.allure_single_file,
        '--allure-single-file',
        help='Write Allure report to a single file.',
    ),
    report_dir: str = typer.Option(
        _DEFAULTS.report_dir,
        '--report-dir',
        help='Report output directory.',
    ),
    report_name: str = typer.Option(
        _DEFAULTS.report_name,
        '--report-name',
        help='Report name prefix.',
    ),
    no_report: bool = typer.Option(
        _DEFAULTS.no_report,
        '--no-report',
        help='Disable report generation.',
    ),
    no_coverage: bool = typer.Option(
        _DEFAULTS.no_coverage,
        '--no-coverage',
        help='Disable coverage collection.',
    ),
    coverage_json: Optional[str] = typer.Option(
        _DEFAULTS.coverage_json,
        '--coverage-json',
        help='Coverage JSON output path.',
    ),
    coverage_xml: Optional[str] = typer.Option(
        _DEFAULTS.coverage_xml,
        '--coverage-xml',
        help='Coverage XML output path.',
    ),
    cov_fail_under: Optional[float] = typer.Option(
        _DEFAULTS.cov_fail_under,
        '--cov-fail-under',
        help='Coverage fail-under threshold.',
    ),
    cov_epsilon: float = typer.Option(
        _DEFAULTS.cov_epsilon,
        '--cov-epsilon',
        help='Coverage epsilon tolerance for fail-under comparison.',
    ),
    no_cov_fail: bool = typer.Option(
        _DEFAULTS.no_cov_fail,
        '--no-cov-fail',
        help='Do not fail on coverage shortfall.',
    ),
    junit_xml: Optional[str] = typer.Option(
        _DEFAULTS.junit_xml,
        '--junit-xml',
        help='JUnit XML output path.',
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
    basetemp: Optional[str] = typer.Option(
        _DEFAULTS.basetemp,
        '--basetemp',
        help='pytest --basetemp override.',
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
    """Run the di-effect test suite with reporting hooks."""
    remainder = _normalize_remainder(list(ctx.args))
    args = SimpleNamespace(
        pytest_args=pytest_args,
        verbose_output=verbose_output,
        skip_registry_sync=skip_registry_sync,
        allure=allure,
        allure_results_dir=allure_results_dir,
        allure_report_dir=allure_report_dir,
        allure_single_file=allure_single_file,
        report_dir=report_dir,
        report_name=report_name,
        no_report=no_report,
        no_coverage=no_coverage,
        coverage_json=coverage_json,
        coverage_xml=coverage_xml,
        cov_fail_under=cov_fail_under,
        cov_epsilon=cov_epsilon,
        no_cov_fail=no_cov_fail,
        junit_xml=junit_xml,
        workers=workers,
        maxfail=maxfail,
        durations=durations,
        fast=fast,
        env_file=env_file,
        no_env_file=no_env_file,
        basetemp=basetemp,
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


def _normalize_remainder(raw_args: List[str]) -> List[str]:
    """Normalize remainder."""
    remainder = list(raw_args)
    if remainder and remainder[0] == 'run':
        remainder = remainder[1:]
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return remainder


def _run_command(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    """Run a command through the evidence logger."""
    return make_evidence_execute(evidence)(command, env, cwd)


def _load_pytest_addopts(root: Path) -> Optional[str]:
    """Load pytest addopts."""
    if _ADDOPTS_ENV in os.environ:
        return os.environ.get(_ADDOPTS_ENV)
    pyproject_path = root / 'pyproject.toml'
    if not pyproject_path.exists():
        return None
    data = load_pyproject(pyproject_path)
    tool = data.get('tool')
    if not isinstance(tool, dict):
        return None
    pytest = tool.get('pytest')
    if not isinstance(pytest, dict):
        return None
    ini_options = pytest.get('ini_options')
    if not isinstance(ini_options, dict):
        return None
    addopts = ini_options.get('addopts')
    return addopts if isinstance(addopts, str) else None


def _has_addopts_override() -> bool:
    """Return True when addopts is overridden via env."""
    return _ADDOPTS_ENV in os.environ


def _strip_addopts(
    addopts: str,
    *,
    strip_cov: bool,
    strip_xdist: bool,
    strip_basetemp: bool,
) -> str:
    """Return strip addopts."""
    tokens = shlex.split(addopts)
    cleaned: List[str] = []
    skip_next = False
    for token in tokens:
        if skip_next:
            skip_next = False
            continue
        if strip_cov and token in ('--cov', '--cov-report'):
            skip_next = True
            continue
        if strip_cov and (token.startswith(('--cov=', '--cov-report=')) or token == '--cov-branch'):
            continue
        if strip_xdist and token in ('-n', '--numprocesses', '--maxprocesses'):
            skip_next = True
            continue
        if strip_xdist and token.startswith(
            ('-n=', '--numprocesses=', '--maxprocesses=', '--dist=')
        ):
            continue
        if strip_basetemp and token == '--basetemp':
            skip_next = True
            continue
        if strip_basetemp and token.startswith('--basetemp='):
            continue
        cleaned.append(token)
    return ' '.join(shlex.quote(token) for token in cleaned)


def _resolve_allure_command(root: Path) -> Optional[List[str]]:
    """Resolve the Allure CLI command."""
    env_override = os.environ.get('ALLURE_BIN', '').strip()
    if env_override:
        candidate = Path(env_override).expanduser()
        if candidate.exists() and candidate.is_file():
            return [str(candidate.resolve())]
        resolved_override = find_executable(env_override)
        if resolved_override:
            return [str(Path(resolved_override).resolve())]
    which = find_executable('allure')
    if which:
        return [which]
    candidates: List[Path] = []
    for tools_root in (root / 'var' / 'tools' / 'allure', root / 'tools' / 'allure'):
        if not tools_root.exists():
            continue
        for entry in sorted(tools_root.iterdir()):
            if not entry.is_dir():
                continue
            for name in ('allure.bat', 'allure'):
                candidate = entry / 'bin' / name
                if candidate.exists():
                    candidates.append(candidate)
    if not candidates:
        return None
    return [str(candidates[-1])]


def _write_allure_environment(results_dir: Path, root: Path) -> None:
    """Write allure environment."""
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
    lines = [f'{key}={value}' for key, value in entries.items()]
    env_path = results_dir / 'environment.properties'
    with env_path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write('\n'.join(lines) + '\n')


def _write_allure_executor(results_dir: Path) -> None:
    """Write allure executor."""
    payload = {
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
    exec_path = results_dir / 'executor.json'
    with exec_path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(cleaned, indent=2))


def _copy_allure_categories(results_dir: Path, root: Path) -> None:
    """Return copy allure categories."""
    source = root / 'tests' / 'allure_categories.json'
    if not source.exists():
        return
    shutil.copy2(str(source), str(results_dir / 'categories.json'))


def _copy_allure_history(results_dir: Path, report_dir: Path) -> None:
    """Return copy allure history."""
    history_src = report_dir / 'history'
    if not history_src.exists():
        return
    history_dst = results_dir / 'history'
    if history_dst.exists():
        shutil.rmtree(str(history_dst))
    shutil.copytree(str(history_src), str(history_dst))


def _prepare_allure_results(results_dir: Path, report_dir: Path, root: Path) -> None:
    """Prepare Allure results directory with metadata."""
    results_dir.mkdir(parents=True, exist_ok=True)
    _write_allure_environment(results_dir, root)
    _write_allure_executor(results_dir)
    _copy_allure_categories(results_dir, root)
    _copy_allure_history(results_dir, report_dir)


def _run_registry_sync(env: dict, root: Path, evidence: EvidenceSession) -> int:
    """Run the registry sync steps before tests."""
    steps = [
        {
            'label': 'Validating policy registry',
            'command': [sys.executable, 'scripts/checks/validate_policy_registry.py'],
        },
        {
            'label': 'Exporting policy registry JSON',
            'command': [sys.executable, 'scripts/generate/export_policy_registry_json.py'],
        },
        {
            'label': 'Updating policy appendix',
            'command': [sys.executable, 'scripts/generate/generate_policy_appendix.py'],
        },
    ]
    execute = make_evidence_execute(evidence)
    return run_labeled_steps_serial(
        steps,
        cwd=root,
        env=env,
        emit=evidence.emit,
        execute=execute,
    )


def _base_pytest_args(args: SimpleNamespace, remainder: List[str]) -> List[str]:
    """Return base pytest args."""
    pytest_args = list(args.pytest_args or [])
    if remainder:
        pytest_args.extend(remainder)
    if not any(arg.startswith('--import-mode') for arg in pytest_args):
        pytest_args = ['--import-mode=importlib', *pytest_args]
    return pytest_args


def _apply_addopts_overrides(
    args: SimpleNamespace,
    root: Path,
    pytest_args: List[str],
) -> List[str]:
    """Apply addopts overrides."""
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


def _resolve_report_root(report_root: Optional[Path], root: Path) -> Path:
    """Resolve report root."""
    return report_root if report_root is not None else root / 'var' / 'reports' / 'tests'


def _apply_basetemp(
    args: SimpleNamespace,
    report_root: Path,
    pytest_args: List[str],
) -> List[str]:
    """Apply basetemp."""
    if args.basetemp is None and platform.system() == 'Windows':
        return pytest_args
    basetemp = (
        Path(args.basetemp) if args.basetemp else report_root / 'pytest-temp' / str(os.getpid())
    )
    basetemp.parent.mkdir(parents=True, exist_ok=True)
    return ['--basetemp', str(basetemp), *pytest_args]


def _apply_allure_pytest_args(args: SimpleNamespace, pytest_args: List[str]) -> List[str]:
    """Apply allure pytest args."""
    if not args.allure:
        return pytest_args
    results_dir = Path(args.allure_results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    pytest_args = [
        '--alluredir',
        args.allure_results_dir,
        '--clean-alluredir',
        *pytest_args,
    ]
    pytest_args.extend(['-n', '0'])
    return pytest_args


def _init_artifacts() -> Dict[str, Optional[str]]:
    """Return init artifacts."""
    return {'junit_xml': None, 'coverage_xml': None, 'coverage_json': None}


def _apply_junit_xml(
    args: SimpleNamespace,
    report_root: Path,
    pytest_args: List[str],
    artifacts: Dict[str, Optional[str]],
) -> None:
    """Apply junit xml."""
    junit_xml = args.junit_xml
    junit_xml = str(report_root / 'junit.xml') if junit_xml is None else junit_xml
    if junit_xml:
        pytest_args.extend(['--junitxml', str(junit_xml)])
        artifacts['junit_xml'] = str(junit_xml)


def _apply_coverage_reports(
    args: SimpleNamespace,
    report_root: Path,
    pytest_args: List[str],
    artifacts: Dict[str, Optional[str]],
) -> None:
    """Apply coverage reports."""
    if args.no_coverage:
        return
    if args.coverage_json:
        pytest_args.extend(['--cov-report', f'json:{args.coverage_json}'])
        artifacts['coverage_json'] = str(args.coverage_json)
    coverage_xml = args.coverage_xml
    coverage_xml = str(report_root / 'coverage.xml') if coverage_xml is None else coverage_xml
    if coverage_xml:
        pytest_args.extend(['--cov-report', f'xml:{coverage_xml}'])
        artifacts['coverage_xml'] = str(coverage_xml)


def _apply_cov_fail(args: SimpleNamespace, pytest_args: List[str]) -> None:
    """Apply cov fail."""
    if args.no_coverage:
        return
    pytest_args.extend(['--cov-fail-under', '0'])


def _apply_worker_args(args: SimpleNamespace, pytest_args: List[str]) -> None:
    """Apply worker args."""
    if args.workers is not None:
        pytest_args.extend(['-n', str(args.workers)])
    if args.maxfail is not None:
        pytest_args.extend(['--maxfail', str(args.maxfail)])
    if args.durations is not None:
        pytest_args.extend(['--durations', str(args.durations)])


def _apply_no_coverage(args: SimpleNamespace, pytest_args: List[str]) -> None:
    """Apply no coverage."""
    if args.no_coverage:
        pytest_args.append('--no-cov')


def _build_pytest_args(
    args: SimpleNamespace,
    remainder: List[str],
    root: Path,
    report_root: Optional[Path],
) -> Tuple[List[str], Dict[str, Optional[str]]]:
    """Build pytest args."""
    pytest_args = _base_pytest_args(args, remainder)
    pytest_args = _apply_addopts_overrides(args, root, pytest_args)
    report_root = _resolve_report_root(report_root, root)
    pytest_args = _apply_basetemp(args, report_root, pytest_args)
    pytest_args = _apply_allure_pytest_args(args, pytest_args)
    artifacts = _init_artifacts()
    _apply_junit_xml(args, report_root, pytest_args, artifacts)
    _apply_coverage_reports(args, report_root, pytest_args, artifacts)
    _apply_cov_fail(args, pytest_args)
    _apply_worker_args(args, pytest_args)
    _apply_no_coverage(args, pytest_args)
    return pytest_args, artifacts


def _is_writable_dir(path: Path) -> bool:
    """Return True when a directory can be created and written."""
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / '.write-probe'
        probe.write_text('probe', encoding='utf-8')
        unlink_missing_ok(probe)
    except OSError:
        return False
    return True


def _configure_test_report(args: SimpleNamespace, env: dict, root: Path) -> Optional[Path]:
    """Configure report output environment variables."""
    if args.no_report:
        return None
    report_dir = Path(args.report_dir) if args.report_dir else root / 'var' / 'reports' / 'tests'
    fallback_dir = root / _REPORT_DIR_FALLBACK_REL
    if not report_dir.is_absolute():
        report_dir = root / report_dir
    if not _is_writable_dir(report_dir):
        if not _is_writable_dir(fallback_dir):
            raise OSError(
                'Unable to write test reports to either '
                f'{report_dir.as_posix()} or {fallback_dir.as_posix()}'
            )
        report_dir = fallback_dir
    env['DI_EFFECT_TEST_REPORT'] = '1'
    env['DI_EFFECT_TEST_REPORT_DIR'] = str(report_dir)
    if args.report_name:
        env['DI_EFFECT_TEST_REPORT_NAME'] = args.report_name
    if not args.no_coverage:
        env.setdefault('COVERAGE_FILE', str(report_dir / '.coverage'))
        env.setdefault('COVERAGE_PROCESS_START', str(root / 'pyproject.toml'))
    else:
        env.pop('COVERAGE_PROCESS_START', None)
    return report_dir


def _run_allure_report(
    args: SimpleNamespace, env: dict, root: Path, evidence: EvidenceSession
) -> int:
    """Generate the Allure HTML report."""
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
    exit_code = _run_command(allure_args, env, root, evidence)
    if exit_code != 0:
        return exit_code
    if not args.allure_single_file:
        evidence.emit(f'Open the report with: allure open {args.allure_report_dir}')
    return 0


def _apply_fast_mode(args: SimpleNamespace) -> None:
    """Apply fast mode."""
    if not args.fast:
        return
    if args.maxfail is None:
        args.maxfail = 1
    args.no_coverage = True
    args.no_report = True
    args.skip_registry_sync = True


def _apply_env_workers(args: SimpleNamespace, evidence: EvidenceSession) -> None:
    """Apply DI_EFFECT_TEST_WORKERS env override."""
    if args.workers is not None:
        return
    raw = os.environ.get('DI_EFFECT_TEST_WORKERS')
    if not raw:
        return
    value = raw.strip()
    if not value:
        return
    if value.lower() == 'auto':
        resolved = os.cpu_count() or 1
        args.workers = max(1, resolved)
        evidence.emit(f'Using DI_EFFECT_TEST_WORKERS=auto -> {args.workers}')
        return
    try:
        resolved = int(value)
    except ValueError:
        evidence.emit(f'Ignoring DI_EFFECT_TEST_WORKERS={raw!r} (not an integer)')
        return
    if resolved < 1:
        evidence.emit(f'Ignoring DI_EFFECT_TEST_WORKERS={raw!r} (must be >= 1)')
        return
    args.workers = resolved
    evidence.emit(f'Using DI_EFFECT_TEST_WORKERS={resolved}')


def _apply_env_durations(args: SimpleNamespace, evidence: EvidenceSession) -> None:
    """Apply DI_EFFECT_TEST_DURATIONS env override."""
    if args.durations is not None:
        return
    raw = os.environ.get('DI_EFFECT_TEST_DURATIONS')
    if not raw:
        return
    value = raw.strip()
    if not value:
        return
    try:
        resolved = int(value)
    except ValueError:
        evidence.emit(f'Ignoring DI_EFFECT_TEST_DURATIONS={raw!r} (not an integer)')
        return
    if resolved < 1:
        evidence.emit(f'Ignoring DI_EFFECT_TEST_DURATIONS={raw!r} (must be >= 1)')
        return
    args.durations = resolved
    evidence.emit(f'Using DI_EFFECT_TEST_DURATIONS={resolved}')


def _apply_env_cov_epsilon(args: SimpleNamespace, evidence: EvidenceSession) -> None:
    """Apply DI_EFFECT_COV_EPSILON env override."""
    raw = os.environ.get('DI_EFFECT_COV_EPSILON')
    if not raw:
        return
    value = raw.strip()
    if not value:
        return
    try:
        resolved = float(value)
    except ValueError:
        evidence.emit(f'Ignoring DI_EFFECT_COV_EPSILON={raw!r} (not a float)')
        return
    if resolved < 0:
        evidence.emit(f'Ignoring DI_EFFECT_COV_EPSILON={raw!r} (must be >= 0)')
        return
    args.cov_epsilon = resolved
    evidence.emit(f'Using DI_EFFECT_COV_EPSILON={resolved}')


def _absolute_path(root: Path, raw: Optional[str]) -> Optional[str]:
    """Return absolute path."""
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = root / path
    return str(path)


def _load_cov_config(root: Path) -> Tuple[Optional[float], Optional[int]]:
    """Load coverage fail-under and precision from pyproject."""
    pyproject_path = root / 'pyproject.toml'
    if not pyproject_path.exists():
        return None, None
    data = load_pyproject(pyproject_path)
    tool = data.get('tool')
    if not isinstance(tool, dict):
        return None, None
    coverage = tool.get('coverage')
    if not isinstance(coverage, dict):
        return None, None
    report = coverage.get('report')
    if not isinstance(report, dict):
        return None, None
    fail_under = report.get('fail_under')
    precision = report.get('precision')
    resolved_fail = float(fail_under) if isinstance(fail_under, (int, float)) else None
    resolved_precision = int(precision) if isinstance(precision, int) else None
    return resolved_fail, resolved_precision


def _resolve_cov_fail_under(args: SimpleNamespace, root: Path) -> Optional[float]:
    """Resolve coverage fail-under threshold."""
    if args.cov_fail_under is not None:
        return float(args.cov_fail_under)
    fail_under, _ = _load_cov_config(root)
    return fail_under


def _resolve_cov_precision(root: Path) -> Optional[int]:
    """Resolve coverage report precision."""
    _, precision = _load_cov_config(root)
    return precision


def _resolve_coverage_xml_path(
    args: SimpleNamespace,
    report_root: Optional[Path],
    root: Path,
) -> Path:
    """Resolve the coverage XML path."""
    if args.coverage_xml:
        return Path(args.coverage_xml)
    report_root = _resolve_report_root(report_root, root)
    return report_root / 'coverage.xml'


def _read_coverage_percent(path: Path) -> Optional[float]:
    """Read coverage percent from a Cobertura XML file."""
    if not path.exists():
        return None
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError, ValueError):
        return None
    line_rate = root.attrib.get('line-rate')
    if line_rate is None:
        return None
    try:
        return float(line_rate) * 100.0
    except (TypeError, ValueError):
        return None


def _enforce_coverage_threshold(
    args: SimpleNamespace,
    root: Path,
    report_root: Optional[Path],
    evidence: EvidenceSession,
) -> int:
    """Enforce coverage threshold with epsilon tolerance."""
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
    epsilon = args.cov_epsilon if args.cov_epsilon is not None else 0.0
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


def _normalize_paths(args: SimpleNamespace, root: Path) -> None:
    """Normalize paths."""
    if args.allure:
        results_dir = _absolute_path(root, args.allure_results_dir)
        report_dir = _absolute_path(root, args.allure_report_dir)
        if results_dir:
            args.allure_results_dir = results_dir
        if report_dir:
            args.allure_report_dir = report_dir
    args.coverage_json = _absolute_path(root, args.coverage_json)
    args.coverage_xml = _absolute_path(root, args.coverage_xml)
    args.junit_xml = _absolute_path(root, args.junit_xml)


def _load_runtime_env(
    args: SimpleNamespace,
    root: Path,
    env: dict,
    evidence: EvidenceSession,
) -> None:
    """Load runtime env."""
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


def _prepare_report_env(args: SimpleNamespace, env: dict, root: Path) -> Optional[Path]:
    """Prepare report env."""
    report_root = _configure_test_report(args, env, root)
    if args.allure:
        env['DI_EFFECT_ALLURE_RESULTS_DIR'] = args.allure_results_dir
        env['DI_EFFECT_ALLURE_REPORT_DIR'] = args.allure_report_dir
    os.environ.update(env)
    return report_root


def _run_pytest_suite(
    args: SimpleNamespace,
    remainder: List[str],
    root: Path,
    env: dict,
    evidence: EvidenceSession,
    report_root: Optional[Path],
) -> int:
    """Run pytest suite."""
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
    args: SimpleNamespace,
    env: dict,
    root: Path,
    evidence: EvidenceSession,
) -> int:
    """Run allure suite."""
    if not args.allure:
        return 0
    _prepare_allure_results(
        Path(args.allure_results_dir),
        Path(args.allure_report_dir),
        root,
    )
    return _run_allure_report(args, env, root, evidence)


def _run(args, remainder: List[str]) -> int:
    """Execute the test runner workflow."""
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='run-tests.log',
        metadata={'tool': 'run_tests'},
    )
    exit_code = 0
    _apply_fast_mode(args)
    _apply_env_workers(args, evidence)
    _apply_env_durations(args, evidence)
    _apply_env_cov_epsilon(args, evidence)
    _normalize_paths(args, root)
    env = apply_pythonpath()
    env.setdefault('DI_EFFECT_RESOURCE_STRICT', '1')
    _load_runtime_env(args, root, env, evidence)
    report_root = _prepare_report_env(args, env, root)

    try:
        if args.verbose_output:
            evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')

        if not args.skip_registry_sync:
            exit_code = _run_registry_sync(env, root, evidence)
            if exit_code != 0:
                return exit_code

        exit_code = _run_pytest_suite(args, remainder, root, env, evidence, report_root)
        if exit_code != 0:
            return exit_code

        exit_code = _enforce_coverage_threshold(args, root, report_root, evidence)
        if exit_code != 0:
            return exit_code

        exit_code = _run_allure_suite(args, env, root, evidence)
        if exit_code != 0:
            return exit_code

        return 0
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'tests',
            extra={
                'status': status,
                'exit_code': exit_code,
                'report_dir': str(report_root) if report_root else None,
            },
        )
        evidence.close(status=status, exit_code=exit_code)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
