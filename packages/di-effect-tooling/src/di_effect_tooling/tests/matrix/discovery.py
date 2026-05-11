"""Matrix test discovery helpers.

Responsibility: discover interpreter env roots and derive executable matrix planning inputs.
Usage: import from matrix runtime and CLI layers that need tracked matrix discovery state.
Boundary: discovery and planning only; matrix execution stays in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import configparser
import os
import re
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

import di_effect_tooling.python.env_roots as python_env_roots
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.evidence.assumptions import record_assumption
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.python.policy import load_python_config
from di_effect_tooling.python.policy import require_python_config_version
from di_effect_tooling.repo.layout.packages import CORE_PACKAGE
from di_effect_tooling.repo.paths.packages import package_path
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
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
_MATRIX_ENV_ROOTS_ENV = 'DI_EFFECT_MATRIX_ENV_ROOTS'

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


def _repo_env_roots(root: Path) -> List[Path]:
    return python_env_roots.repo_env_roots(
        root,
        rel_paths=python_env_roots.DEFAULT_ENV_ROOT_RELS,
    )


def _build_env_roots(root: Path) -> List[Path]:
    return python_env_roots.build_env_roots(
        root,
        env_name=_MATRIX_ENV_ROOTS_ENV,
        rel_paths=python_env_roots.DEFAULT_ENV_ROOT_RELS,
    )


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


def _load_policy_range(root: Path) -> Optional[Tuple[Tuple[int, int], Tuple[int, int]]]:
    try:
        policy = load_python_config(root)
        min_policy = require_python_config_version(policy, key='min')
        max_policy = require_python_config_version(policy, key='max')
    except (OSError, TypeError, ValueError):
        return None
    return min_policy, max_policy


def _read_requires_python(root: Path) -> Optional[str]:
    path = package_path(CORE_PACKAGE, root) / 'pyproject.toml'
    if not path.exists():
        return None
    try:
        content = read_text(path, encoding='utf-8')
    except OSError:
        return None
    match = _REQUIRES_PYTHON_PATTERN.search(content)
    return match.group(1) if match else None


def _parse_requires_python_spec(spec: str) -> Tuple[Tuple[int, int], Tuple[int, int]]:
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
    policy_range = _load_policy_range(root)
    if policy_range:
        return policy_range
    spec = _read_requires_python(root)
    if not spec:
        return _SUPPORTED_MIN, _SUPPORTED_MAX
    return _parse_requires_python_spec(spec)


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


def _resolve_python(explicit: Optional[str], candidates: Iterable[str]) -> Optional[str]:
    if explicit:
        if Path(explicit).is_absolute() or os.path.sep in explicit:
            return explicit
        resolved = find_executable(explicit)
        return resolved or explicit
    for candidate in candidates:
        if Path(candidate).is_absolute() or os.path.sep in candidate:
            if Path(candidate).exists():
                return candidate
        else:
            found = find_executable(candidate)
            if found:
                return found
    return None


def _build_candidates(version: str, root: Path) -> List[str]:
    short = version.replace('.', '')
    candidates: List[str] = []
    env_names = ('py' + short, 'test-py' + short)
    env_roots = _build_env_roots(root)
    if os.name == 'nt':
        for base in env_roots:
            for env_name in env_names:
                candidates.append(str(Path(base) / env_name / 'python.exe'))
        candidates.append(str(root / ('.python' + short) / 'python.exe'))
    else:
        for base in env_roots:
            for env_name in env_names:
                candidates.append(str(Path(base) / env_name / 'bin' / 'python'))
        candidates.append(str(root / ('.python' + short) / 'bin' / 'python'))
    candidates.extend(['python' + version, 'python' + short])
    return candidates


def _build_env_for_python(
    python_exe: str, base_env: Optional[Dict[str, str]] = None
) -> Dict[str, str]:
    env = dict(base_env or os.environ)
    python_dir = Path(python_exe).resolve().parent
    env_root = python_dir.parent if python_dir.name.lower() in ('bin', 'scripts') else python_dir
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
    if (env_root / 'pyvenv.cfg').exists():
        env['VIRTUAL_ENV'] = str(env_root)
    else:
        env.pop('VIRTUAL_ENV', None)
    env.pop('CONDA_PREFIX', None)
    env.pop('CONDA_DEFAULT_ENV', None)
    env.pop('MAMBA_ROOT_PREFIX', None)
    env.pop('PYTHONHOME', None)
    env['PYTHONNOUSERSITE'] = '1'
    return env


def _explicit_python_map(args: RuntimeNamespace) -> Dict[str, object]:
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


def _resolve_envlist(root: Path, args: RuntimeNamespace, evidence: EvidenceSession) -> List[str]:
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
