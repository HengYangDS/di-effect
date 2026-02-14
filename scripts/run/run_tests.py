"""Cross-platform test runner for di-effect."""

import json
import os
import platform
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._evidence import EVIDENCE_DIR_OPTION  # noqa: E402
from scripts._shared._evidence import EVIDENCE_TAG_OPTION  # noqa: E402
from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import record_assumption  # noqa: E402
from scripts._shared._evidence import validate_evidence_options  # noqa: E402
from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import as_list  # noqa: E402
from scripts._shared._script_utils import ensure_duckdb_path  # noqa: E402
from scripts._shared._script_utils import load_env_file  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._script_utils import resolve_env_file  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    try:
        import tomli as tomllib  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit('tomllib or tomli is required to parse pyproject.toml') from exc


# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run di-effect tests.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)

PYTEST_ARGS_OPTION = typer.Option(None, '--pytest-args', help='Extra pytest args.')


# ============================================================================
# Commands
# ============================================================================


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    pytest_args: Optional[List[str]] = PYTEST_ARGS_OPTION,
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print extra diagnostics.'),
    skip_registry_sync: bool = typer.Option(
        False, '--skip-registry-sync', help='Skip registry sync.'
    ),
    allure: bool = typer.Option(False, '--allure', help='Enable Allure report.'),
    allure_results_dir: str = typer.Option(
        'var/reports/tests/allure-results',
        '--allure-results-dir',
        help='Allure results output directory.',
    ),
    allure_report_dir: str = typer.Option(
        'var/reports/tests/allure-report',
        '--allure-report-dir',
        help='Allure report output directory.',
    ),
    allure_single_file: bool = typer.Option(
        False, '--allure-single-file', help='Generate single-file Allure report.'
    ),
    report_dir: str = typer.Option(
        'var/reports/tests', '--report-dir', help='Report output directory.'
    ),
    report_name: str = typer.Option('summary', '--report-name', help='Report name.'),
    no_report: bool = typer.Option(False, '--no-report', help='Disable report generation.'),
    no_coverage: bool = typer.Option(False, '--no-coverage', help='Disable coverage.'),
    coverage_json: Optional[str] = typer.Option(
        None, '--coverage-json', help='Write coverage JSON to path.'
    ),
    coverage_xml: Optional[str] = typer.Option(
        None, '--coverage-xml', help='Write coverage XML to path.'
    ),
    cov_fail_under: Optional[float] = typer.Option(
        None, '--cov-fail-under', help='Coverage fail under threshold.'
    ),
    no_cov_fail: bool = typer.Option(False, '--no-cov-fail', help='Disable coverage fail gate.'),
    junit_xml: Optional[str] = typer.Option(None, '--junit-xml', help='Write junit XML to path.'),
    workers: Optional[int] = typer.Option(None, '--workers', help='xdist worker count.'),
    maxfail: Optional[int] = typer.Option(None, '--maxfail', help='Stop after N failures.'),
    durations: Optional[int] = typer.Option(None, '--durations', help='Show slowest N tests.'),
    fast: bool = typer.Option(False, '--fast', help='Run tests in fast mode.'),
    env_file: Optional[str] = typer.Option(
        None, '--env-file', help='Env file for integration tests.'
    ),
    no_env_file: bool = typer.Option(False, '--no-env-file', help='Disable env file loading.'),
    basetemp: Optional[str] = typer.Option(None, '--basetemp', help='Override pytest basetemp.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    remainder = list(ctx.args)
    while remainder and remainder[0] == '--':
        remainder = remainder[1:]
    if remainder and remainder[0] == 'run':
        remainder = remainder[1:]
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


def run_command(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    return evidence.run_command(command, env=env, cwd=cwd)


def _load_pytest_addopts(root: Path) -> Optional[str]:
    pyproject_path = root / 'pyproject.toml'
    if not pyproject_path.exists():
        return None
    data = tomllib.loads(pyproject_path.read_text(encoding='utf-8-sig'))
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
    return ' '.join(cleaned)


def resolve_allure_command(root: Path) -> Optional[List[str]]:
    env_path = os.environ.get('ALLURE_BIN')
    if env_path:
        return [env_path]
    which = shutil.which('allure')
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
    def _run_git(args: List[str]) -> Optional[str]:
        try:
            result = subprocess.run(
                ['git', *args],
                cwd=str(root),
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
            )
        except OSError:
            return None
        if result.returncode != 0:
            return None
        return result.stdout.rstrip()

    entries = {
        'python.version': sys.version.split()[0],
        'platform': platform.platform(),
        'os': platform.system(),
        'cwd': str(root),
    }
    branch = _run_git(['rev-parse', '--abbrev-ref', 'HEAD'])
    if branch:
        entries['git.branch'] = branch
    commit = _run_git(['rev-parse', '--short', 'HEAD'])
    if commit:
        entries['git.commit'] = commit
    dirty = _run_git(['status', '--porcelain'])
    if dirty is not None:
        entries['git.dirty'] = 'true' if dirty else 'false'
    lines = [f'{key}={value}' for key, value in entries.items()]
    env_path = results_dir / 'environment.properties'
    with env_path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write('\n'.join(lines) + '\n')


def _write_allure_executor(results_dir: Path) -> None:
    payload = {
        'name': os.environ.get('CI_JOB_NAME') or os.environ.get('USERNAME') or 'local',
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
    source = root / 'tests' / 'allure_categories.json'
    if not source.exists():
        return
    shutil.copy2(str(source), str(results_dir / 'categories.json'))


def _copy_allure_history(results_dir: Path, report_dir: Path) -> None:
    history_src = report_dir / 'history'
    if not history_src.exists():
        return
    history_dst = results_dir / 'history'
    if history_dst.exists():
        shutil.rmtree(str(history_dst))
    shutil.copytree(str(history_src), str(history_dst))


def prepare_allure_results(results_dir: Path, report_dir: Path, root: Path) -> None:
    results_dir.mkdir(parents=True, exist_ok=True)
    _write_allure_environment(results_dir, root)
    _write_allure_executor(results_dir)
    _copy_allure_categories(results_dir, root)
    _copy_allure_history(results_dir, report_dir)


def run_registry_sync(env: dict, root: Path, evidence: EvidenceSession) -> int:
    steps = [
        (
            'Validating policy registry...',
            [sys.executable, 'scripts/checks/validate_policy_registry.py'],
        ),
        (
            'Exporting policy registry JSON...',
            [sys.executable, 'scripts/generate/export_policy_registry_json.py'],
        ),
        (
            'Updating policy appendix...',
            [sys.executable, 'scripts/generate/generate_policy_appendix.py'],
        ),
    ]
    for message, command in steps:
        evidence.emit(message)
        exit_code = run_command(command, env, root, evidence)
        if exit_code != 0:
            return exit_code
    return 0


def build_pytest_args(  # noqa: C901, PLR0912
    args: SimpleNamespace,
    remainder: List[str],
    root: Path,
    report_root: Optional[Path],
) -> Tuple[List[str], Dict[str, Optional[str]]]:
    pytest_args = as_list(args.pytest_args)
    if remainder:
        pytest_args.extend(remainder)

    if not any(arg.startswith('--import-mode') for arg in pytest_args):
        pytest_args = ['--import-mode=importlib', *pytest_args]

    strip_cov = args.no_coverage
    strip_xdist = args.workers is not None or args.allure
    strip_basetemp = True
    if strip_cov or strip_xdist or strip_basetemp:
        addopts = _load_pytest_addopts(root)
        if addopts:
            cleaned = _strip_addopts(
                addopts,
                strip_cov=strip_cov,
                strip_xdist=strip_xdist,
                strip_basetemp=strip_basetemp,
            )
            if cleaned != addopts:
                pytest_args = ['-o', f'addopts={cleaned}', *pytest_args]

    if report_root is None:
        report_root = root / 'var' / 'reports' / 'tests'
    basetemp = (
        Path(args.basetemp) if args.basetemp else report_root / 'pytest-temp' / str(os.getpid())
    )
    basetemp.parent.mkdir(parents=True, exist_ok=True)
    pytest_args = ['--basetemp', str(basetemp), *pytest_args]

    if args.allure:
        results_dir = Path(args.allure_results_dir)
        results_dir.mkdir(parents=True, exist_ok=True)
        pytest_args = [
            '--alluredir',
            args.allure_results_dir,
            '--clean-alluredir',
            *pytest_args,
        ]
        pytest_args.extend(['-n', '0'])
    artifacts: Dict[str, Optional[str]] = {
        'junit_xml': None,
        'coverage_xml': None,
        'coverage_json': None,
    }
    junit_xml = args.junit_xml
    if junit_xml is None and report_root is not None:
        junit_xml = str(report_root / 'junit.xml')
    if junit_xml:
        pytest_args.extend(['--junitxml', str(junit_xml)])
        artifacts['junit_xml'] = str(junit_xml)
    if args.coverage_json and not args.no_coverage:
        pytest_args.extend(['--cov-report', f'json:{args.coverage_json}'])
        artifacts['coverage_json'] = str(args.coverage_json)
    coverage_xml = args.coverage_xml
    if coverage_xml is None and report_root is not None and not args.no_coverage:
        coverage_xml = str(report_root / 'coverage.xml')
    if coverage_xml and not args.no_coverage:
        pytest_args.extend(['--cov-report', f'xml:{coverage_xml}'])
        artifacts['coverage_xml'] = str(coverage_xml)
    if args.no_cov_fail:
        pytest_args.extend(['--cov-fail-under', '0'])
    elif args.cov_fail_under is not None:
        pytest_args.extend(['--cov-fail-under', str(args.cov_fail_under)])
    if args.workers is not None:
        pytest_args.extend(['-n', str(args.workers)])
    if args.maxfail is not None:
        pytest_args.extend(['--maxfail', str(args.maxfail)])
    if args.durations is not None:
        pytest_args.extend(['--durations', str(args.durations)])
    if args.no_coverage:
        pytest_args.append('--no-cov')
    return pytest_args, artifacts


def configure_test_report(args: SimpleNamespace, env: dict, root: Path) -> Optional[Path]:
    if args.no_report:
        return None
    report_dir = Path(args.report_dir) if args.report_dir else root / 'var' / 'reports' / 'tests'
    if not report_dir.is_absolute():
        report_dir = root / report_dir
    report_dir.mkdir(parents=True, exist_ok=True)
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


def run_allure_report(
    args: SimpleNamespace, env: dict, root: Path, evidence: EvidenceSession
) -> int:
    evidence.emit('Generating Allure report...')
    allure_cmd = resolve_allure_command(root)
    if allure_cmd is None:
        evidence.emit('ERROR: Allure CLI not found. Set ALLURE_BIN or install the CLI.')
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
    exit_code = run_command(allure_args, env, root, evidence)
    if exit_code != 0:
        return exit_code
    if not args.allure_single_file:
        evidence.emit(f'Open the report with: allure open {args.allure_report_dir}')
    return 0


def _run(args, remainder: List[str]) -> int:  # noqa: C901, PLR0912, PLR0915
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='run-tests.log',
        metadata={'tool': 'run_tests'},
    )
    exit_code = 0
    if args.fast:
        if args.workers is None:
            args.workers = 0
        if args.maxfail is None:
            args.maxfail = 1
        args.no_coverage = True
    if args.allure:
        results_dir = Path(args.allure_results_dir)
        report_dir = Path(args.allure_report_dir)
        if not results_dir.is_absolute():
            results_dir = root / results_dir
        if not report_dir.is_absolute():
            report_dir = root / report_dir
        args.allure_results_dir = str(results_dir)
        args.allure_report_dir = str(report_dir)
    if args.coverage_json:
        coverage_path = Path(args.coverage_json)
        if not coverage_path.is_absolute():
            coverage_path = root / coverage_path
        args.coverage_json = str(coverage_path)
    if args.coverage_xml:
        coverage_xml = Path(args.coverage_xml)
        if not coverage_xml.is_absolute():
            coverage_xml = root / coverage_xml
        args.coverage_xml = str(coverage_xml)
    if args.junit_xml:
        junit_xml = Path(args.junit_xml)
        if not junit_xml.is_absolute():
            junit_xml = root / junit_xml
        args.junit_xml = str(junit_xml)
    env = apply_pythonpath()
    if not args.no_env_file:
        env_file = resolve_env_file(root, args.env_file)
        if env_file:
            env.update(load_env_file(env_file))
            ensure_duckdb_path(env, root)
            if args.verbose_output:
                evidence.emit(f'E2E env loaded from {env_file}')
        else:
            record_assumption(
                evidence.evidence_dir,
                context='env file not found',
                decision='use environment variables only',
                alternatives=['explicit --env-file', '--no-env-file'],
                reason='continue tests without blocking on env file discovery',
                revisit=True,
            )
    report_root = configure_test_report(args, env, root)
    if args.allure:
        env['DI_EFFECT_ALLURE_RESULTS_DIR'] = args.allure_results_dir
        env['DI_EFFECT_ALLURE_REPORT_DIR'] = args.allure_report_dir
    os.environ.update(env)

    try:
        if args.verbose_output:
            evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')

        if not args.skip_registry_sync:
            exit_code = run_registry_sync(env, root, evidence)
            if exit_code != 0:
                return exit_code

        pytest_args, artifacts = build_pytest_args(args, remainder, root, report_root)
        if artifacts.get('junit_xml'):
            env['DI_EFFECT_JUNIT_XML'] = artifacts['junit_xml']
        if artifacts.get('coverage_xml'):
            env['DI_EFFECT_COVERAGE_XML'] = artifacts['coverage_xml']
        if artifacts.get('coverage_json'):
            env['DI_EFFECT_COVERAGE_JSON'] = artifacts['coverage_json']
        evidence.emit('Running pytest...')
        exit_code = run_command([sys.executable, '-m', 'pytest', *pytest_args], env, root, evidence)
        if exit_code != 0:
            return exit_code

        if args.allure:
            prepare_allure_results(
                Path(args.allure_results_dir),
                Path(args.allure_report_dir),
                root,
            )
            exit_code = run_allure_report(args, env, root, evidence)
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
# Entry Point
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
