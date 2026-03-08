"""Environment and matrix planning helpers for matrix test runner."""

# ============================================================================
# Imports
# ============================================================================

import configparser
import os
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.cache import cache
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_timed_command
from di_effect_tooling.python.policy import load_python_config
from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.packages import package_path

# ============================================================================
# Config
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
            result = run_timed_command([exe, 'info', '--base'])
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
