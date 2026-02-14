"""Run test matrix across multiple Python versions."""

import configparser
import json
import os
import re
import shutil
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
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
from scripts._shared._python_config import load_python_config  # noqa: E402
from scripts._shared._run_tests_args import append_run_tests_args  # noqa: E402
from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import as_list  # noqa: E402
from scripts._shared._script_utils import load_env_file  # noqa: E402
from scripts._shared._script_utils import normalize_path  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._script_utils import resolve_env_file  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

# ============================================================================
# Configuration
# ============================================================================

_DEFAULT_ENVLIST = [
    'py36',
    'py37',
    'py38',
    'py39',
    'py310',
    'py311',
    'py312',
    'py313',
]
_PYTHON_SHORT_LEN = 2
_PYTHON_VERSION_PARTS = 2
_SUPPORTED_MIN = (3, 6)
_SUPPORTED_MAX = (3, 13)
_REQUIRES_PYTHON_PATTERN = re.compile(r'requires-python\s*=\s*[\'"]([^\'"]+)[\'"]')


# ============================================================================
# Helpers
# ============================================================================


def _normalize_root(value: Optional[Path]) -> Optional[Path]:
    if value is None:
        return None
    try:
        resolved = value.expanduser().resolve()
    except OSError:
        return None
    return resolved if resolved.exists() else None


def _conda_root_from_exe(path: Path) -> Optional[Path]:
    name = path.name.lower()
    if not name.startswith('conda') and not name.startswith('mamba'):
        return None
    root = path.parent
    if root.name.lower() in ('scripts', 'condabin', 'bin'):
        root = root.parent
    return _normalize_root(root)


def _conda_roots_from_env() -> List[Path]:
    roots: List[Path] = []
    for key in ('CONDA_EXE', 'MAMBA_EXE', 'MICROMAMBA_EXE'):
        value = os.environ.get(key)
        if not value:
            continue
        root = _conda_root_from_exe(Path(value))
        if root is not None:
            roots.append(root)

    prefix = os.environ.get('CONDA_PREFIX')
    if prefix:
        prefix_path = _normalize_root(Path(prefix))
        if prefix_path is not None:
            if prefix_path.parent.name.lower() == 'envs':
                roots.append(prefix_path.parent.parent)
            else:
                roots.append(prefix_path)

    mamba_root = os.environ.get('MAMBA_ROOT_PREFIX')
    if mamba_root:
        root = _normalize_root(Path(mamba_root))
        if root is not None:
            roots.append(root)
    return roots


def _conda_roots_from_cmd() -> List[Path]:
    roots: List[Path] = []
    for exe in ('conda', 'mamba', 'micromamba'):
        if not shutil.which(exe):
            continue
        try:
            output = subprocess.check_output(
                [exe, 'info', '--base'],
                universal_newlines=True,
                stderr=subprocess.DEVNULL,
            ).strip()
        except (OSError, subprocess.SubprocessError):
            continue
        root = _normalize_root(Path(output))
        if root is not None:
            roots.append(root)
    return roots


@lru_cache(maxsize=1)
def _get_conda_roots() -> Tuple[Path, ...]:
    roots: List[Path] = []
    for root in _conda_roots_from_env():
        if root not in roots:
            roots.append(root)
    for root in _conda_roots_from_cmd():
        if root not in roots:
            roots.append(root)
    return tuple(roots)


# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run di-effect tests across a Python matrix.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)

PYTEST_ARGS_OPTION = typer.Option(None, '--pytest-args', help='Extra pytest arguments.')


# ============================================================================
# Commands
# ============================================================================


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    python36: Optional[str] = typer.Option(None, '--python36', help='Path to Python 3.6.'),
    python37: Optional[str] = typer.Option(None, '--python37', help='Path to Python 3.7.'),
    python38: Optional[str] = typer.Option(None, '--python38', help='Path to Python 3.8.'),
    python39: Optional[str] = typer.Option(None, '--python39', help='Path to Python 3.9.'),
    python310: Optional[str] = typer.Option(None, '--python310', help='Path to Python 3.10.'),
    python311: Optional[str] = typer.Option(None, '--python311', help='Path to Python 3.11.'),
    python312: Optional[str] = typer.Option(None, '--python312', help='Path to Python 3.12.'),
    python313: Optional[str] = typer.Option(None, '--python313', help='Path to Python 3.13.'),
    envlist: Optional[str] = typer.Option(None, '--envlist', help='Override tox envlist.'),
    pytest_args: Optional[List[str]] = PYTEST_ARGS_OPTION,
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print extra diagnostics.'),
    skip_registry_sync: bool = typer.Option(
        False, '--skip-registry-sync', help='Skip registry sync.'
    ),
    allure: bool = typer.Option(False, '--allure', help='Enable Allure report.'),
    reports_dir: str = typer.Option(
        'var/reports/tests/matrix', '--reports-dir', help='Reports directory.'
    ),
    allure_single_file: bool = typer.Option(
        False, '--allure-single-file', help='Generate single-file Allure report.'
    ),
    stop_on_failure: bool = typer.Option(False, '--stop-on-failure', help='Stop on first failure.'),
    continue_on_missing: bool = typer.Option(
        False, '--continue-on-missing', help='Skip missing interpreters.'
    ),
    no_coverage: bool = typer.Option(False, '--no-coverage', help='Disable coverage.'),
    workers: Optional[int] = typer.Option(None, '--workers', help='xdist worker count.'),
    maxfail: Optional[int] = typer.Option(None, '--maxfail', help='Stop after N failures.'),
    durations: Optional[int] = typer.Option(None, '--durations', help='Show slowest N tests.'),
    fast: bool = typer.Option(False, '--fast', help='Run tests in fast mode.'),
    cov_fail_under: Optional[float] = typer.Option(
        None, '--cov-fail-under', help='Coverage fail under threshold.'
    ),
    no_cov_fail: bool = typer.Option(False, '--no-cov-fail', help='Disable coverage fail gate.'),
    env_file: Optional[str] = typer.Option(
        None, '--env-file', help='Env file for integration tests.'
    ),
    no_env_file: bool = typer.Option(False, '--no-env-file', help='Disable env file loading.'),
    bootstrap: bool = typer.Option(
        True, '--bootstrap/--no-bootstrap', help='Bootstrap matrix envs.'
    ),
    bootstrap_requirements: str = typer.Option(
        'requirements-dev.txt',
        '--bootstrap-requirements',
        help='Requirements file for bootstrap.',
    ),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    remainder = list(ctx.args)
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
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
        no_cov_fail=no_cov_fail,
        env_file=env_file,
        no_env_file=no_env_file,
        bootstrap=bootstrap,
        bootstrap_requirements=bootstrap_requirements,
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


def _parse_envlist(value: str) -> List[str]:
    tokens = re.split(r'[,\s]+', value.strip())
    return [token for token in tokens if token]


def _load_tox_envlist(root: Path) -> List[str]:
    tox_path = root / 'tox.ini'
    if not tox_path.exists():
        return _build_default_envlist(root)
    parser = configparser.ConfigParser()
    parser.read(str(tox_path), encoding='utf-8')
    envlist = parser.get('tox', 'envlist', fallback='').strip()
    if not envlist:
        return _build_default_envlist(root)
    parsed = _parse_envlist(envlist)
    return parsed or _build_default_envlist(root)


def _env_to_version(env_name: str) -> Optional[str]:
    if not env_name.startswith('py'):
        return None
    digits = env_name[2:]
    if not digits.isdigit():
        return None
    if len(digits) == _PYTHON_SHORT_LEN:
        major = digits[0]
        minor = digits[1]
    else:
        major = digits[0]
        minor = digits[1:]
    return f'{major}.{minor}'


def _parse_version_tuple(version: str) -> Optional[Tuple[int, int]]:
    parts = version.split('.')
    if len(parts) != _PYTHON_VERSION_PARTS:
        return None
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return None


def _resolve_supported_range(  # noqa: C901
    root: Path,
) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    try:
        policy = load_python_config(root)
    except (OSError, TypeError, ValueError):
        policy = {}
    min_policy = _parse_version_tuple(
        policy.get('min', '') if isinstance(policy.get('min'), str) else ''
    )
    max_policy = _parse_version_tuple(
        policy.get('max', '') if isinstance(policy.get('max'), str) else ''
    )
    if min_policy and max_policy:
        return min_policy, max_policy

    path = root / 'packages' / 'di-effect-core' / 'pyproject.toml'
    if not path.exists():
        return _SUPPORTED_MIN, _SUPPORTED_MAX
    try:
        content = path.read_text(encoding='utf-8-sig')
    except OSError:
        return _SUPPORTED_MIN, _SUPPORTED_MAX
    match = _REQUIRES_PYTHON_PATTERN.search(content)
    if not match:
        return _SUPPORTED_MIN, _SUPPORTED_MAX
    spec = match.group(1)
    min_version = _SUPPORTED_MIN
    max_version = _SUPPORTED_MAX
    for raw in spec.split(','):
        token = raw.strip()
        if token.startswith('>='):
            parsed = _parse_version_tuple(token[2:].strip())
            if parsed:
                min_version = parsed
        elif token.startswith('>'):
            parsed = _parse_version_tuple(token[1:].strip())
            if parsed:
                min_version = (parsed[0], parsed[1] + 1)
        elif token.startswith('<='):
            parsed = _parse_version_tuple(token[2:].strip())
            if parsed:
                max_version = parsed
        elif token.startswith('<'):
            parsed = _parse_version_tuple(token[1:].strip())
            if parsed:
                max_version = (
                    (parsed[0], parsed[1] - 1) if parsed[1] > 0 else (parsed[0] - 1, 99)
                )
    return min_version, max_version


def _build_default_envlist(root: Path) -> List[str]:
    supported_min, supported_max = _resolve_supported_range(root)
    if supported_min[0] != supported_max[0]:
        return list(_DEFAULT_ENVLIST)
    envs = [
        f'py{supported_min[0]}{minor}' for minor in range(supported_min[1], supported_max[1] + 1)
    ]
    return envs or list(_DEFAULT_ENVLIST)


def _is_supported_version(
    version: str,
    *,
    supported_min: Tuple[int, int],
    supported_max: Tuple[int, int],
) -> bool:
    parsed = _parse_version_tuple(version)
    if not parsed:
        return False
    return supported_min <= parsed <= supported_max


def resolve_python(explicit: Optional[str], candidates: Iterable[str]) -> Optional[str]:
    if explicit:
        return explicit
    for candidate in candidates:
        if os.path.isabs(candidate) or os.path.sep in candidate:
            if os.path.exists(candidate):
                return candidate
        else:
            found = shutil.which(candidate)
            if found:
                return found
    return None


def build_candidates(version: str, root: Path) -> List[str]:  # noqa: C901
    short = version.replace('.', '')
    candidates = []
    conda_env_names = ('py' + short, 'test-py' + short)
    if os.name == 'nt':
        home = Path.home()
        user_root = home.resolve()
        allow_system_conda = os.environ.get('DI_EFFECT_MATRIX_SYSTEM_CONDA') == '1'
        conda_envs = [
            home / '.conda' / 'envs',
        ]
        if allow_system_conda:
            conda_envs.extend(
                [
                    Path('C:/ProgramData/Miniconda3/envs'),
                    Path('D:/ProgramData/Miniconda3/envs'),
                    Path('D:/Miniconda3/envs'),
                    Path('D:/Anaconda3/envs'),
                ]
            )

        for base in _get_conda_roots():
            if allow_system_conda:
                conda_envs.append(base / 'envs')
            else:
                try:
                    base_resolved = base.resolve()
                except OSError:
                    continue
                if str(base_resolved).lower().startswith(str(user_root).lower() + os.sep):
                    conda_envs.append(base / 'envs')
        for base in conda_envs:
            for env_name in conda_env_names:
                candidates.append(str(base / env_name / 'python.exe'))
        candidates.append(str(root / ('.python' + short) / 'python.exe'))
    else:
        conda_envs = [
            Path.home() / 'miniconda3' / 'envs',
            Path.home() / 'anaconda3' / 'envs',
        ]
        for base in _get_conda_roots():
            conda_envs.append(base / 'envs')
        for base in conda_envs:
            for env_name in conda_env_names:
                candidates.append(str(base / env_name / 'bin' / 'python'))
        candidates.append(str(root / ('.python' + short) / 'bin' / 'python'))
    candidates.extend(['python' + version, 'python' + short])
    return candidates


def build_env_for_python(
    python_exe: str, base_env: Optional[Dict[str, str]] = None
) -> Dict[str, str]:
    env = dict(base_env or os.environ)
    python_dir = Path(python_exe).resolve().parent
    path_entries = [str(python_dir)]
    candidate_paths = [
        python_dir / 'Scripts',
        python_dir / 'Library' / 'bin',
        python_dir / 'Library' / 'mingw-w64' / 'bin',
        python_dir / 'Library' / 'usr' / 'bin',
        python_dir / 'DLLs',
    ]
    for candidate in candidate_paths:
        if candidate.exists():
            path_entries.append(str(candidate))
    existing_path = env.get('PATH', '')
    env['PATH'] = os.pathsep.join([*path_entries, existing_path])

    if (python_dir / 'conda-meta').exists():
        env['CONDA_PREFIX'] = str(python_dir)
        env['CONDA_DEFAULT_ENV'] = python_dir.name
    else:
        env.pop('CONDA_PREFIX', None)
        env.pop('CONDA_DEFAULT_ENV', None)

    env.pop('PYTHONHOME', None)
    env['PYTHONNOUSERSITE'] = '1'
    return env


def run_with_tee(
    command: List[str],
    env: dict,
    cwd: Path,
    log_path: Path,
    evidence: Optional[EvidenceSession] = None,
) -> int:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open('w', encoding='utf-8') as handle:
        try:
            process = subprocess.Popen(
                command,
                cwd=str(cwd),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
            )
        except OSError as exc:
            message = f'Failed to start {command[0]}: {exc}\n'
            sys.stdout.write(message)
            handle.write(message)
            if evidence and evidence.log_handle:
                evidence.log_handle.write(message)
                evidence.log_handle.flush()
            return 1
        assert process.stdout is not None
        for line in process.stdout:
            sys.stdout.write(line)
            handle.write(line)
            if evidence and evidence.log_handle:
                evidence.log_handle.write(line)
                evidence.log_handle.flush()
    return process.wait()


def _check_ssl_module(
    python_exe: str,
    env: dict,
    cwd: Path,
    log_path: Path,
    evidence: Optional[EvidenceSession] = None,
) -> bool:
    command = [python_exe, '-c', 'import ssl; print(ssl.OPENSSL_VERSION)']
    try:
        result = subprocess.run(
            command,
            check=False, env=env,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
        )
    except OSError as exc:
        message = f'Failed to check ssl for {python_exe}: {exc}\n'
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open('a', encoding='utf-8') as handle:
            sys.stdout.write(message)
            handle.write(message)
            if evidence and evidence.log_handle:
                evidence.log_handle.write(message)
                evidence.log_handle.flush()
        return False
    output = result.stdout or ''
    if result.returncode == 0:
        return True
    message = (
        'Python ssl module is unavailable; pip cannot fetch dependencies.\n'
        f'Interpreter: {python_exe}\n'
        f'Output: {output}\n'
    )
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open('a', encoding='utf-8') as handle:
        sys.stdout.write(message)
        handle.write(message)
        if evidence and evidence.log_handle:
            evidence.log_handle.write(message)
            evidence.log_handle.flush()
    return False


def bootstrap_requirements(
    python_exe: str,
    env: dict,
    cwd: Path,
    log_path: Path,
    requirements: Path,
    evidence: Optional[EvidenceSession] = None,
) -> int:
    if not requirements.exists():
        message = f'Requirements file not found: {requirements}\n'
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open('w', encoding='utf-8') as handle:
            sys.stdout.write(message)
            handle.write(message)
        if evidence and evidence.log_handle:
            evidence.log_handle.write(message)
            evidence.log_handle.flush()
        return 1
    if not _check_ssl_module(python_exe, env, cwd, log_path, evidence):
        return 1
    command = [
        python_exe,
        '-m',
        'pip',
        'install',
        '--disable-pip-version-check',
        '-r',
        str(requirements),
    ]
    return run_with_tee(command, env, cwd, log_path, evidence)


def _format_timestamp(ts: float) -> str:
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(ts))


def _load_summary(path: Path) -> Optional[Dict[str, object]]:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None


def _render_matrix_markdown(payload: Dict[str, object]) -> str:
    lines = ['# Matrix Summary', '']
    lines.append(f'- Generated: {payload.get("generated_at")}')
    lines.append(f'- Reports root: {payload.get("reports_root")}')
    lines.append(f'- Total environments: {payload.get("total_envs")}')
    lines.append('')
    lines.append(
        '| env | status | exit | python | duration_s | selected | failed | error | log | report | allure |'
    )
    lines.append('| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- | --- |')
    for entry in payload.get('results', []):
        summary = entry.get('summary') or {}
        outcomes = summary.get('outcomes') or {}
        artifacts = summary.get('artifacts') or {}
        duration = summary.get('duration_s')
        selected = summary.get('selected')
        failed = outcomes.get('failed')
        error = outcomes.get('error')
        python_exe = entry.get('python') or '-'
        log_path = entry.get('log') or '-'
        report_md = entry.get('report_md') or '-'
        allure_report = artifacts.get('allure_report_dir') or '-'
        lines.append(
            f'| `{entry.get("env")}` | {entry.get("status")} | {entry.get("exit_code")} | '
            f'`{python_exe}` | {duration if duration is not None else "-"} | '
            f'{selected if selected is not None else "-"} | {failed if failed is not None else "-"} | '
            f'{error if error is not None else "-"} | `{log_path}` | `{report_md}` | `{allure_report}` |'
        )
    lines.append('')
    return '\n'.join(lines)


def _write_matrix_summary(reports_root: Path, results: List[Dict[str, object]]) -> None:
    status_counts: Dict[str, int] = {}
    for entry in results:
        status = entry.get('status') or 'unknown'
        status_counts[status] = status_counts.get(status, 0) + 1
    payload = {
        'schema_version': 1,
        'generated_at': _format_timestamp(time.time()),
        'reports_root': str(reports_root),
        'total_envs': len(results),
        'status_counts': status_counts,
        'results': results,
    }
    json_path = reports_root / 'matrix-summary.json'
    md_path = reports_root / 'matrix-summary.md'
    with json_path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(payload, indent=2))
    with md_path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(_render_matrix_markdown(payload))


def _copy_matrix_summary(reports_root: Path, evidence_dir: Optional[Path]) -> None:
    if not evidence_dir:
        return
    for name in ('matrix-summary.json', 'matrix-summary.md'):
        source = reports_root / name
        if not source.exists():
            continue
        destination = evidence_dir / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def _run(args, remainder: List[str]) -> int:  # noqa: C901, PLR0912, PLR0915
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='matrix-tests.log',
        metadata={'tool': 'run_matrix_tests'},
    )

    supported_min, supported_max = _resolve_supported_range(root)
    run_tests = root / 'scripts' / 'run' / 'run_tests.py'
    reports_root = normalize_path(Path(args.reports_dir), root)
    reports_root.mkdir(parents=True, exist_ok=True)
    evidence.emit(f'reports_dir={reports_root}')
    if evidence.evidence_dir:
        evidence.emit(f'evidence_dir={evidence.evidence_dir}')

    def finalize(code: int) -> int:
        status = 'success' if code == 0 else 'failed'
        evidence.record_latest(
            'matrix_tests',
            extra={
                'status': status,
                'exit_code': code,
                'reports_dir': str(reports_root),
                'summary_json': str(reports_root / 'matrix-summary.json'),
                'summary_md': str(reports_root / 'matrix-summary.md'),
            },
        )
        evidence.close(status=status, exit_code=code)
        return code

    pytest_args = as_list(args.pytest_args)
    if remainder:
        pytest_args.extend(remainder)

    base_env = dict(os.environ)
    base_env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    if not args.no_env_file:
        env_file = resolve_env_file(root, args.env_file)
        if env_file:
            base_env.update(load_env_file(env_file))
            if args.verbose_output:
                evidence.emit(f'E2E env loaded from {env_file}')
        else:
            record_assumption(
                evidence.evidence_dir,
                context='env file not found',
                decision='use environment variables only',
                alternatives=['explicit --env-file', '--no-env-file'],
                reason='continue matrix run without blocking on env file discovery',
                revisit=True,
            )

    explicit_map = {
        'py36': args.python36,
        'py37': args.python37,
        'py38': args.python38,
        'py39': args.python39,
        'py310': args.python310,
        'py311': args.python311,
        'py312': args.python312,
        'py313': args.python313,
    }
    envlist = _load_tox_envlist(root)
    if args.envlist:
        envlist = _parse_envlist(args.envlist)
    else:
        record_assumption(
            evidence.evidence_dir,
            context='envlist not provided',
            decision='use tox envlist or default fallback',
            alternatives=['explicit --envlist'],
            reason='ensure matrix coverage without manual input',
        )

    matrix = []
    for env_name in envlist:
        version = _env_to_version(env_name)
        if not version:
            continue
        if not _is_supported_version(
            version,
            supported_min=supported_min,
            supported_max=supported_max,
        ):
            evidence.emit(
                f'Skipping unsupported env {env_name} (python {version}); '
                f'supported range is {supported_min[0]}.{supported_min[1]}-'
                f'{supported_max[0]}.{supported_max[1]}.'
            )
            continue
        explicit = explicit_map.get(env_name)
        python_exe = resolve_python(explicit, build_candidates(version, root))
        matrix.append((env_name, version, python_exe))

    results: List[Dict[str, object]] = []
    first = True

    for name, _version, python_exe in matrix:
        if not python_exe or not Path(python_exe).exists():
            message = f'Missing python executable for {name}: {python_exe or "<unset>"}'
            evidence.emit(message)
            results.append(
                {
                    'env': name,
                    'python': python_exe,
                    'status': 'missing',
                    'exit_code': 1,
                    'log': None,
                    'report_dir': None,
                    'report_md': None,
                    'summary': None,
                }
            )
            if not args.continue_on_missing:
                return finalize(1)
            first = False
            continue

        env = build_env_for_python(python_exe, base_env)
        if env.get('DI_EFFECT_IT_DUCKDB_PATH'):
            env['DI_EFFECT_IT_DUCKDB_PATH'] = ':memory:'
        if name == 'py37':
            env['PYTEST_XDIST_AUTO_NUM_WORKERS'] = '2'
        env.setdefault('DI_EFFECT_PROPERTY_TESTS', '1')
        env.setdefault('DI_EFFECT_LEGACY_TESTS', '1')
        env = apply_pythonpath(env, root)
        log_path = reports_root / (name + '.log')
        report_dir = reports_root / name
        bootstrap_log = reports_root / (name + '-bootstrap.log')

        if args.bootstrap:
            requirements_path = normalize_path(Path(args.bootstrap_requirements), root)
            evidence.emit(f'--- [{name}] bootstrap: {requirements_path} ---')
            bootstrap_exit = bootstrap_requirements(
                python_exe,
                env,
                root,
                bootstrap_log,
                requirements_path,
                evidence,
            )
            if bootstrap_exit != 0:
                results.append(
                    {
                        'env': name,
                        'python': python_exe,
                        'status': 'bootstrap_failed',
                        'exit_code': bootstrap_exit,
                        'log': str(bootstrap_log),
                        'report_dir': None,
                        'report_md': None,
                        'summary': None,
                    }
                )
                if args.stop_on_failure:
                    _write_matrix_summary(reports_root, results)
                    _copy_matrix_summary(reports_root, evidence.evidence_dir)
                    return finalize(bootstrap_exit)
                first = False
                continue

        evidence.emit(f'=== [{name}] python: {python_exe} ===')
        run_args = [python_exe, str(run_tests)]
        append_run_tests_args(
            run_args,
            no_env_file=True,
            skip_registry_sync=args.skip_registry_sync or not first,
            verbose_output=args.verbose_output,
            fast=args.fast,
            no_coverage=args.no_coverage,
            no_cov_fail=args.no_cov_fail,
            cov_fail_under=args.cov_fail_under,
            workers=args.workers,
            maxfail=args.maxfail,
            durations=args.durations,
            report_dir=str(report_dir),
            report_name='summary',
            allure=args.allure,
            allure_results_dir=str(reports_root / ('allure-results-' + name))
            if args.allure
            else None,
            allure_report_dir=str(reports_root / ('allure-report-' + name))
            if args.allure
            else None,
            allure_single_file=args.allure_single_file,
            pytest_args=pytest_args,
        )
        if evidence.evidence_dir:
            env_evidence_dir = evidence.evidence_dir / 'matrix' / name
            run_args.extend(['--evidence-dir', str(env_evidence_dir)])

        exit_code = run_with_tee(run_args, env, root, log_path, evidence)
        status = 'passed' if exit_code == 0 else 'failed'
        summary_path = report_dir / 'summary.json'
        summary_payload = _load_summary(summary_path)
        summary = None
        if summary_payload:
            summary = {
                'status': summary_payload.get('status'),
                'duration_s': summary_payload.get('run', {}).get('duration_s'),
                'selected': summary_payload.get('collection', {}).get('selected'),
                'outcomes': summary_payload.get('outcomes', {}),
                'artifacts': summary_payload.get('artifacts', {}),
            }
        results.append(
            {
                'env': name,
                'python': python_exe,
                'status': status,
                'exit_code': exit_code,
                'log': str(log_path),
                'report_dir': str(report_dir),
                'report_md': str(report_dir / 'summary.md'),
                'summary': summary,
            }
        )

        if exit_code != 0 and args.stop_on_failure:
            _write_matrix_summary(reports_root, results)
            _copy_matrix_summary(reports_root, evidence.evidence_dir)
            return finalize(exit_code)

        first = False

    evidence.emit('')
    evidence.emit('Matrix summary:')
    for entry in results:
        evidence.emit(
            f'{entry.get("env"):<6} {entry.get("status"):<7} '
            f'exit={entry.get("exit_code")} log={entry.get("log")}'
        )

    _write_matrix_summary(reports_root, results)
    _copy_matrix_summary(reports_root, evidence.evidence_dir)

    if any(entry.get('status') != 'passed' for entry in results):
        return finalize(1)
    return finalize(0)


# ============================================================================
# Entry Point
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
