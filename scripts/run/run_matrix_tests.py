"""Run test matrix across multiple Python versions."""

# ============================================================================
# Imports
# ============================================================================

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
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.python.policy import load_python_config
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.repo.env import resolve_env_file
from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.packages import package_path
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.tests.run_args import append_run_tests_args

try:
    from di_effect_compat.cache import cache
except ImportError:
    cache = lru_cache(maxsize=None)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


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
    remainder = _normalize_remainder(list(ctx.args))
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


def _normalize_remainder(raw_args: List[str]) -> List[str]:
    """Normalize remainder."""
    remainder = list(raw_args)
    if remainder and remainder[0] == 'run':
        remainder = remainder[1:]
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return remainder


def _normalize_root(value: Optional[Path]) -> Optional[Path]:
    """Normalize root."""
    if value is None:
        return None
    try:
        resolved = value.expanduser().resolve()
    except OSError:
        return None
    return resolved if resolved.exists() else None


def _conda_root_from_exe(path: Path) -> Optional[Path]:
    """Return conda root from exe."""
    name = path.name.lower()
    if not name.startswith('conda') and not name.startswith('mamba'):
        return None
    root = path.parent
    if root.name.lower() in ('scripts', 'condabin', 'bin'):
        root = root.parent
    return _normalize_root(root)


def _conda_roots_from_env() -> List[Path]:
    """Return conda roots from env."""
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
    """Return conda roots from cmd."""
    roots: List[Path] = []
    for exe in ('conda', 'mamba', 'micromamba'):
        if not find_executable(exe):
            continue
        try:
            result = run_command(
                [exe, 'info', '--base'],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            continue
        if result.returncode != 0:
            continue
        output = (result.stdout or '').strip()
        if not output:
            continue
        root = _normalize_root(Path(output))
        if root is not None:
            roots.append(root)
    return roots


@cache
def _get_conda_roots() -> Tuple[Path, ...]:
    """Return conda roots."""
    roots: List[Path] = []
    for root in _conda_roots_from_env():
        if root not in roots:
            roots.append(root)
    for root in _conda_roots_from_cmd():
        if root not in roots:
            roots.append(root)
    return tuple(roots)


def _parse_envlist(value: str) -> List[str]:
    """Parse envlist."""
    tokens = re.split(r'[,\s]+', value.strip())
    return [token for token in tokens if token]


def _load_tox_envlist(root: Path) -> List[str]:
    """Load tox envlist."""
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
    """Read env to version."""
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
    """Parse version tuple."""
    parts = version.split('.')
    if len(parts) != _PYTHON_VERSION_PARTS:
        return None
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return None


def _load_policy_range(root: Path) -> Optional[Tuple[Tuple[int, int], Tuple[int, int]]]:
    """Load policy range."""
    try:
        policy = load_python_config(root)
    except (OSError, TypeError, ValueError):
        return None
    min_policy = _parse_version_tuple(
        policy.get('min', '') if isinstance(policy.get('min'), str) else ''
    )
    max_policy = _parse_version_tuple(
        policy.get('max', '') if isinstance(policy.get('max'), str) else ''
    )
    if min_policy and max_policy:
        return min_policy, max_policy
    return None


def _read_requires_python(root: Path) -> Optional[str]:
    """Read requires python."""
    path = package_path(CORE_PACKAGE, root) / 'pyproject.toml'
    if not path.exists():
        return None
    try:
        content = read_text(path, encoding='utf-8-sig')
    except OSError:
        return None
    match = _REQUIRES_PYTHON_PATTERN.search(content)
    return match.group(1) if match else None


def _parse_requires_python_spec(spec: str) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    """Parse requires python spec."""
    min_version = _SUPPORTED_MIN
    max_version = _SUPPORTED_MAX
    for raw in spec.split(','):
        token = raw.strip()
        if token.startswith('>='):
            parsed = _parse_version_tuple(token[2:].strip())
            if parsed:
                min_version = parsed
            continue
        if token.startswith('>'):
            parsed = _parse_version_tuple(token[1:].strip())
            if parsed:
                min_version = (parsed[0], parsed[1] + 1)
            continue
        if token.startswith('<='):
            parsed = _parse_version_tuple(token[2:].strip())
            if parsed:
                max_version = parsed
            continue
        if token.startswith('<'):
            parsed = _parse_version_tuple(token[1:].strip())
            if parsed:
                max_version = (parsed[0] - 1, 99) if parsed[1] == 0 else (parsed[0], parsed[1] - 1)
    return min_version, max_version


def _resolve_supported_range(
    root: Path,
) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    """Resolve supported range."""
    policy_range = _load_policy_range(root)
    if policy_range:
        return policy_range
    spec = _read_requires_python(root)
    if not spec:
        return _SUPPORTED_MIN, _SUPPORTED_MAX
    return _parse_requires_python_spec(spec)


def _build_default_envlist(root: Path) -> List[str]:
    """Build default envlist."""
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
    """Return whether supported version."""
    parsed = _parse_version_tuple(version)
    if not parsed:
        return False
    return supported_min <= parsed <= supported_max


def _resolve_python(explicit: Optional[str], candidates: Iterable[str]) -> Optional[str]:
    """Resolve a Python executable from explicit value or candidates."""
    if explicit:
        return explicit
    for candidate in candidates:
        if os.path.isabs(candidate) or os.path.sep in candidate:
            if os.path.exists(candidate):
                return candidate
        else:
            found = find_executable(candidate)
            if found:
                return found
    return None


def _build_windows_candidates() -> List[str]:
    """Build windows candidates."""
    candidates: List[str] = []
    home = Path.home()
    user_root = home.resolve()
    allow_system_conda = get_env_bool('DI_EFFECT_MATRIX_SYSTEM_CONDA', default=False)
    conda_envs = [home / '.conda' / 'envs']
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
            continue
        try:
            base_resolved = base.resolve()
        except OSError:
            continue
        if str(base_resolved).lower().startswith(str(user_root).lower() + os.sep):
            conda_envs.append(base / 'envs')
    for base in conda_envs:
        candidates.append(str(base))
    return candidates


def _build_posix_candidates() -> List[str]:
    """Build posix candidates."""
    conda_envs = [
        Path.home() / 'miniconda3' / 'envs',
        Path.home() / 'anaconda3' / 'envs',
    ]
    for base in _get_conda_roots():
        conda_envs.append(base / 'envs')
    return [str(base) for base in conda_envs]


def _build_candidates(version: str, root: Path) -> List[str]:
    """Build candidate Python executables for a version."""
    short = version.replace('.', '')
    candidates: List[str] = []
    conda_env_names = ('py' + short, 'test-py' + short)
    if os.name == 'nt':
        conda_envs = _build_windows_candidates()
        for base in conda_envs:
            for env_name in conda_env_names:
                candidates.append(str(Path(base) / env_name / 'python.exe'))
        candidates.append(str(root / ('.python' + short) / 'python.exe'))
    else:
        conda_envs = _build_posix_candidates()
        for base in conda_envs:
            for env_name in conda_env_names:
                candidates.append(str(Path(base) / env_name / 'bin' / 'python'))
        candidates.append(str(root / ('.python' + short) / 'bin' / 'python'))
    candidates.extend(['python' + version, 'python' + short])
    return candidates


def _build_env_for_python(
    python_exe: str, base_env: Optional[Dict[str, str]] = None
) -> Dict[str, str]:
    """Build an environment with the target Python on PATH."""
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


def _run_with_tee(
    command: List[str],
    env: dict,
    cwd: Path,
    log_path: Path,
    evidence: Optional[EvidenceSession] = None,
) -> int:
    """Run a command while teeing output to a log file."""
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
    """Return check ssl module."""
    command = [python_exe, '-c', 'import ssl, sys; sys.stdout.write(ssl.OPENSSL_VERSION)']
    try:
        result = run_command(
            command,
            env=env,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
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


def _get_python_version(
    python_exe: str,
    env: dict,
    cwd: Path,
    log_path: Path,
    evidence: Optional[EvidenceSession] = None,
) -> Optional[Tuple[int, int]]:
    """Return the (major, minor) version for a Python executable."""
    command = [
        python_exe,
        '-c',
        'import sys; sys.stdout.write(f"{sys.version_info[0]}.{sys.version_info[1]}")',
    ]
    try:
        result = run_command(
            command,
            env=env,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    except OSError as exc:
        message = f'Failed to detect python version for {python_exe}: {exc}\n'
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open('a', encoding='utf-8') as handle:
            sys.stdout.write(message)
            handle.write(message)
            if evidence and evidence.log_handle:
                evidence.log_handle.write(message)
                evidence.log_handle.flush()
        return None
    output = (result.stdout or '').strip()
    if result.returncode != 0:
        message = (
            f'Failed to detect python version for {python_exe} (exit {result.returncode}).\n'
            f'Output: {output}\n'
        )
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open('a', encoding='utf-8') as handle:
            sys.stdout.write(message)
            handle.write(message)
            if evidence and evidence.log_handle:
                evidence.log_handle.write(message)
                evidence.log_handle.flush()
        return None
    if output:
        parsed = _parse_version_tuple(output.splitlines()[-1].strip())
        if parsed:
            return parsed
    message = f'Unable to parse python version for {python_exe}: {output}\n'
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open('a', encoding='utf-8') as handle:
        sys.stdout.write(message)
        handle.write(message)
        if evidence and evidence.log_handle:
            evidence.log_handle.write(message)
            evidence.log_handle.flush()
    return None


def _maybe_upgrade_pip(
    python_exe: str,
    env: dict,
    cwd: Path,
    log_path: Path,
    evidence: Optional[EvidenceSession] = None,
) -> int:
    """Upgrade pip to a compatible version when needed."""
    version = _get_python_version(python_exe, env, cwd, log_path, evidence)
    if version is None:
        return 0
    pip_spec = 'pip<24' if version <= (3, 7) else 'pip'
    command = [
        python_exe,
        '-m',
        'pip',
        'install',
        '--disable-pip-version-check',
        '--upgrade',
        pip_spec,
    ]
    return _run_with_tee(command, env, cwd, log_path, evidence)


def _bootstrap_requirements(
    python_exe: str,
    env: dict,
    cwd: Path,
    log_path: Path,
    requirements: Path,
    evidence: Optional[EvidenceSession] = None,
) -> int:
    """Install bootstrap requirements for a Python executable."""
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
    upgrade_exit = _maybe_upgrade_pip(python_exe, env, cwd, log_path, evidence)
    if upgrade_exit != 0:
        return upgrade_exit
    command = [
        python_exe,
        '-m',
        'pip',
        'install',
        '--disable-pip-version-check',
        '-r',
        str(requirements),
    ]
    return _run_with_tee(command, env, cwd, log_path, evidence)


def _format_timestamp(ts: float) -> str:
    """Format timestamp."""
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(ts))


def _load_summary(path: Path) -> Optional[Dict[str, object]]:
    """Load summary."""
    if not path.exists():
        return None
    try:
        return json.loads(read_text(path, encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None


def _render_matrix_markdown(payload: Dict[str, object]) -> str:
    """Render matrix markdown."""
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
    """Write matrix summary."""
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
    """Return copy matrix summary."""
    if not evidence_dir:
        return
    for name in ('matrix-summary.json', 'matrix-summary.md'):
        source = reports_root / name
        if not source.exists():
            continue
        destination = evidence_dir / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


class _RunContext(NamedTuple):
    """Run context."""

    python_exe: str
    run_tests: Path
    report_dir: Path
    reports_root: Path
    pytest_args: List[str]
    first: bool
    evidence_dir: Optional[Path]
    env_name: str


def _prepare_reports_root(root: Path, args: SimpleNamespace, evidence: EvidenceSession) -> Path:
    """Prepare reports root."""
    reports_root = normalize_path(Path(args.reports_dir), root)
    reports_root.mkdir(parents=True, exist_ok=True)
    evidence.emit(f'reports_dir={reports_root}')
    if evidence.evidence_dir:
        evidence.emit(f'evidence_dir={evidence.evidence_dir}')
    return reports_root


def _finalize_matrix(evidence: EvidenceSession, reports_root: Path, code: int) -> int:
    """Return finalize matrix."""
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


def _prepare_pytest_args(args: SimpleNamespace, remainder: List[str]) -> List[str]:
    """Prepare pytest args."""
    pytest_args = list(args.pytest_args or [])
    if remainder:
        pytest_args.extend(remainder)
    return pytest_args


def _prepare_base_env(args: SimpleNamespace, root: Path, evidence: EvidenceSession) -> dict:
    """Prepare base env."""
    base_env = dict(os.environ)
    base_env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    if args.no_env_file:
        return base_env
    env_file = resolve_env_file(root, args.env_file)
    if env_file:
        base_env.update(load_env_file(env_file))
        if args.verbose_output:
            evidence.emit(f'E2E env loaded from {env_file}')
        return base_env
    record_assumption(
        evidence.evidence_dir,
        context='env file not found',
        decision='use environment variables only',
        alternatives=['explicit --env-file', '--no-env-file'],
        reason='continue matrix run without blocking on env file discovery',
        revisit=True,
    )
    return base_env


def _explicit_python_map(args: SimpleNamespace) -> dict:
    """Build explicit python map."""
    return {
        'py36': args.python36,
        'py37': args.python37,
        'py38': args.python38,
        'py39': args.python39,
        'py310': args.python310,
        'py311': args.python311,
        'py312': args.python312,
        'py313': args.python313,
    }


def _resolve_envlist(root: Path, args: SimpleNamespace, evidence: EvidenceSession) -> List[str]:
    """Resolve envlist."""
    envlist = _load_tox_envlist(root)
    if args.envlist:
        return _parse_envlist(args.envlist)
    record_assumption(
        evidence.evidence_dir,
        context='envlist not provided',
        decision='use tox envlist or default fallback',
        alternatives=['explicit --envlist'],
        reason='ensure matrix coverage without manual input',
    )
    return envlist


def _build_matrix(
    envlist: List[str],
    root: Path,
    supported_min: Tuple[int, int],
    supported_max: Tuple[int, int],
    explicit_map: dict,
    evidence: EvidenceSession,
) -> List[Tuple[str, str, Optional[str]]]:
    """Build matrix."""
    matrix: List[Tuple[str, str, Optional[str]]] = []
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
        python_exe = _resolve_python(explicit, _build_candidates(version, root))
        matrix.append((env_name, version, python_exe))
    return matrix


def _missing_python_entry(name: str, python_exe: Optional[str]) -> Dict[str, object]:
    """Build missing python entry."""
    return {
        'env': name,
        'python': python_exe,
        'status': 'missing',
        'exit_code': 1,
        'log': None,
        'report_dir': None,
        'report_md': None,
        'summary': None,
    }


def _apply_env_defaults(
    name: str,
    python_exe: str,
    base_env: dict,
    root: Path,
) -> dict:
    """Apply env defaults."""
    env = _build_env_for_python(python_exe, base_env)
    if env.get('DI_EFFECT_IT_DUCKDB_PATH'):
        env['DI_EFFECT_IT_DUCKDB_PATH'] = ':memory:'
    if name == 'py37':
        env['PYTEST_XDIST_AUTO_NUM_WORKERS'] = '2'
    env.setdefault('DI_EFFECT_PROPERTY_TESTS', '1')
    return apply_pythonpath(env, root)


def _maybe_bootstrap_env(
    *,
    name: str,
    python_exe: str,
    env: dict,
    root: Path,
    reports_root: Path,
    requirements_path: Path,
    evidence: EvidenceSession,
    bootstrap: bool,
) -> Optional[Dict[str, object]]:
    """Return maybe bootstrap env."""
    if not bootstrap:
        return None
    bootstrap_log = reports_root / (name + '-bootstrap.log')
    evidence.emit(f'--- [{name}] bootstrap: {requirements_path} ---')
    bootstrap_exit = _bootstrap_requirements(
        python_exe,
        env,
        root,
        bootstrap_log,
        requirements_path,
        evidence,
    )
    if bootstrap_exit == 0:
        return None
    return {
        'env': name,
        'python': python_exe,
        'status': 'bootstrap_failed',
        'exit_code': bootstrap_exit,
        'log': str(bootstrap_log),
        'report_dir': None,
        'report_md': None,
        'summary': None,
    }


def _build_run_args(ctx: _RunContext, args: SimpleNamespace) -> List[str]:
    """Build run args."""
    run_args = [ctx.python_exe, str(ctx.run_tests)]
    overrides = {
        'no_env_file': True,
        'skip_registry_sync': args.skip_registry_sync or not ctx.first,
        'report_dir': str(ctx.report_dir),
        'report_name': 'summary',
    }
    if args.allure:
        overrides['allure_results_dir'] = str(ctx.reports_root / ('allure-results-' + ctx.env_name))
        overrides['allure_report_dir'] = str(ctx.reports_root / ('allure-report-' + ctx.env_name))
        overrides['allure_single_file'] = args.allure_single_file
    append_run_tests_args(run_args, args, overrides=overrides, pytest_args=ctx.pytest_args)
    if ctx.evidence_dir:
        env_evidence_dir = ctx.evidence_dir / 'matrix' / ctx.env_name
        run_args.extend(['--evidence-dir', str(env_evidence_dir)])
    return run_args


def _load_run_summary(report_dir: Path) -> Optional[Dict[str, object]]:
    """Load run summary."""
    summary_path = report_dir / 'summary.json'
    summary_payload = _load_summary(summary_path)
    if not summary_payload:
        return None
    return {
        'status': summary_payload.get('status'),
        'duration_s': summary_payload.get('run', {}).get('duration_s'),
        'selected': summary_payload.get('collection', {}).get('selected'),
        'outcomes': summary_payload.get('outcomes', {}),
        'artifacts': summary_payload.get('artifacts', {}),
    }


def _record_env_result(
    *,
    name: str,
    python_exe: str,
    exit_code: int,
    log_path: Path,
    report_dir: Path,
) -> Dict[str, object]:
    """Return record env result."""
    status = 'passed' if exit_code == 0 else 'failed'
    return {
        'env': name,
        'python': python_exe,
        'status': status,
        'exit_code': exit_code,
        'log': str(log_path),
        'report_dir': str(report_dir),
        'report_md': str(report_dir / 'summary.md'),
        'summary': _load_run_summary(report_dir),
    }


def _emit_matrix_summary(evidence: EvidenceSession, results: List[Dict[str, object]]) -> None:
    """Emit matrix summary."""
    evidence.emit('')
    evidence.emit('Matrix summary:')
    for entry in results:
        evidence.emit(
            f'{entry.get("env"):<6} {entry.get("status"):<7} '
            f'exit={entry.get("exit_code")} log={entry.get("log")}'
        )


def _run(args, remainder: List[str]) -> int:
    """Run."""
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='matrix-tests.log',
        metadata={'tool': 'run_matrix_tests'},
    )
    supported_min, supported_max = _resolve_supported_range(root)
    run_tests = root / 'scripts' / 'run' / 'run_tests.py'
    reports_root = _prepare_reports_root(root, args, evidence)
    pytest_args = _prepare_pytest_args(args, remainder)
    base_env = _prepare_base_env(args, root, evidence)
    envlist = _resolve_envlist(root, args, evidence)
    explicit_map = _explicit_python_map(args)
    matrix = _build_matrix(
        envlist,
        root,
        supported_min,
        supported_max,
        explicit_map,
        evidence,
    )

    results: List[Dict[str, object]] = []
    first = True
    requirements_path = normalize_path(Path(args._bootstrap_requirements), root)

    for name, _version, python_exe in matrix:
        if not python_exe or not Path(python_exe).exists():
            message = f'Missing python executable for {name}: {python_exe or "<unset>"}'
            evidence.emit(message)
            results.append(_missing_python_entry(name, python_exe))
            if not args.continue_on_missing:
                return _finalize_matrix(evidence, reports_root, 1)
            first = False
            continue

        env = _apply_env_defaults(name, python_exe, base_env, root)
        log_path = reports_root / (name + '.log')
        report_dir = reports_root / name

        bootstrap_entry = _maybe_bootstrap_env(
            name=name,
            python_exe=python_exe,
            env=env,
            root=root,
            reports_root=reports_root,
            requirements_path=requirements_path,
            evidence=evidence,
            bootstrap=args.bootstrap,
        )
        if bootstrap_entry:
            results.append(bootstrap_entry)
            if args.stop_on_failure:
                _write_matrix_summary(reports_root, results)
                _copy_matrix_summary(reports_root, evidence.evidence_dir)
                return _finalize_matrix(evidence, reports_root, bootstrap_entry['exit_code'])
            first = False
            continue

        evidence.emit(f'=== [{name}] python: {python_exe} ===')
        run_ctx = _RunContext(
            python_exe=python_exe,
            run_tests=run_tests,
            report_dir=report_dir,
            reports_root=reports_root,
            pytest_args=pytest_args,
            first=first,
            evidence_dir=evidence.evidence_dir,
            env_name=name,
        )
        run_args = _build_run_args(run_ctx, args)
        exit_code = _run_with_tee(run_args, env, root, log_path, evidence)
        results.append(
            _record_env_result(
                name=name,
                python_exe=python_exe,
                exit_code=exit_code,
                log_path=log_path,
                report_dir=report_dir,
            )
        )

        if exit_code != 0 and args.stop_on_failure:
            _write_matrix_summary(reports_root, results)
            _copy_matrix_summary(reports_root, evidence.evidence_dir)
            return _finalize_matrix(evidence, reports_root, exit_code)

        first = False

    _emit_matrix_summary(evidence, results)

    _write_matrix_summary(reports_root, results)
    _copy_matrix_summary(reports_root, evidence.evidence_dir)

    if any(entry.get('status') != 'passed' for entry in results):
        return _finalize_matrix(evidence, reports_root, 1)
    return _finalize_matrix(evidence, reports_root, 0)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
