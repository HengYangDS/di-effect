"""Single host-development environment contract helpers.

Responsibility: load the tracked host env contract and related baseline files.
Usage: import from bootstrap-sensitive host environment flows.
Boundary: file reads only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Tuple

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python < 3.11 fallback
    tomllib = None  # type: ignore[assignment]

# ============================================================================
# Types and Constants
# ============================================================================

HOST_ENV_CONTRACT_REL_PATH = Path('.config') / 'tooling' / 'repo' / 'host_env.toml'
_CONDA_ENV_NAME_RE = re.compile(r'^name\s*:\s*(?P<value>.+?)\s*$')
_CONDA_PYTHON_RE = re.compile(r'^\s*-\s*python\s*=\s*(?P<value>[^\s#]+)')
_PYTHON_MINOR_PARTS = 2


class HostEnvContract(NamedTuple):
    """Resolved host environment contract payload."""

    root: Path
    policy_path: Path
    env_name: str
    python_version: str
    environment_file: Path
    requirements_group: str
    manager_candidates: Tuple[str, ...]
    forbidden_local_env_paths: Tuple[Path, ...]


class CondaEnvironmentBaseline(NamedTuple):
    """Minimal baseline extracted from the tracked conda environment file."""

    path: Path
    name: str
    python_version: str


# ============================================================================
# Helpers
# ============================================================================


def resolve_repo_root(start: Optional[Path] = None) -> Path:
    """Resolve the repository root from one starting path."""
    candidate = Path(start).expanduser().resolve() if start is not None else Path.cwd().resolve()
    if candidate.is_file():
        candidate = candidate.parent
    parents = (candidate, *tuple(candidate.parents))
    for parent in parents:
        if (parent / 'pyproject.toml').is_file() and (parent / 'packages').is_dir():
            return parent
    for parent in parents:
        if (parent / 'pyproject.toml').is_file():
            return parent
    return candidate


def load_host_env_contract(root: Optional[Path] = None) -> HostEnvContract:
    """Load and validate the tracked host-development environment contract."""
    resolved_root = _resolve_contract_root(root)
    policy_path = (resolved_root / HOST_ENV_CONTRACT_REL_PATH).resolve()
    if not policy_path.is_file():
        message = 'Host env contract not found: {0}'.format(policy_path)
        raise RuntimeError(message)
    payload = _load_host_env_mapping(policy_path)
    raw_host_env = payload.get('host_env')
    if not isinstance(raw_host_env, dict):
        message = 'Host env contract missing [host_env] table: {0}'.format(policy_path)
        raise TypeError(message)
    env_name = _require_non_empty_string(raw_host_env.get('name'), key='host_env.name')
    python_version = _require_non_empty_string(raw_host_env.get('python'), key='host_env.python')
    environment_file_token = _require_non_empty_string(
        raw_host_env.get('environment_file'),
        key='host_env.environment_file',
    )
    requirements_group = _require_non_empty_string(
        raw_host_env.get('requirements_group'),
        key='host_env.requirements_group',
    )
    manager_candidates = _require_string_tuple(
        raw_host_env.get('manager_candidates'),
        key='host_env.manager_candidates',
    )
    forbidden_paths = _optional_string_tuple(
        raw_host_env.get('forbidden_local_env_paths'),
        key='host_env.forbidden_local_env_paths',
    )
    environment_file = _resolve_relative_path(resolved_root, environment_file_token)
    return HostEnvContract(
        root=resolved_root,
        policy_path=policy_path,
        env_name=env_name,
        python_version=python_version,
        environment_file=environment_file,
        requirements_group=requirements_group,
        manager_candidates=manager_candidates,
        forbidden_local_env_paths=tuple(
            _resolve_relative_path(resolved_root, value) for value in forbidden_paths
        ),
    )


def default_ide_sdk_name(contract: HostEnvContract) -> str:
    """Return the canonical PyCharm SDK name for the host environment."""
    return 'Python {0} ({1})'.format(contract.python_version, contract.env_name)


def load_conda_environment_baseline(contract: HostEnvContract) -> CondaEnvironmentBaseline:
    """Extract the tracked conda env name and Python version from environment.yml."""
    path = contract.environment_file
    if not path.is_file():
        message = 'Tracked conda environment file not found: {0}'.format(path)
        raise RuntimeError(message)
    name = ''
    python_version = ''
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        if not name:
            name_match = _CONDA_ENV_NAME_RE.match(raw_line)
            if name_match is not None:
                name = str(name_match.group('value') or '').strip()
                continue
        if not python_version:
            python_match = _CONDA_PYTHON_RE.match(raw_line)
            if python_match is not None:
                python_version = str(python_match.group('value') or '').strip()
                continue
        if name and python_version:
            break
    if not name:
        message = 'Conda environment baseline missing name: {0}'.format(path)
        raise RuntimeError(message)
    if not python_version:
        message = 'Conda environment baseline missing python spec: {0}'.format(path)
        raise RuntimeError(message)
    return CondaEnvironmentBaseline(path=path, name=name, python_version=python_version)


def normalize_python_minor(version: str) -> str:
    """Normalize one Python version string to major.minor form."""
    token = str(version or '').strip()
    parts = token.split('.')
    if len(parts) >= _PYTHON_MINOR_PARTS and parts[0].isdigit() and parts[1].isdigit():
        return '{0}.{1}'.format(parts[0], parts[1])
    return token


def _resolve_contract_root(root: Optional[Path]) -> Path:
    """Resolve the effective root for the host-env contract lookup."""
    if root is None:
        return resolve_repo_root()
    candidate = Path(root).expanduser().resolve()
    if candidate.is_file():
        candidate = candidate.parent
    direct_policy = (candidate / HOST_ENV_CONTRACT_REL_PATH).resolve()
    if direct_policy.is_file():
        return candidate
    return resolve_repo_root(candidate)


def _load_host_env_mapping(policy_path: Path) -> dict:
    """Load the host env contract TOML into one Python mapping."""
    payload = policy_path.read_text(encoding='utf-8')
    if tomllib is not None:
        parsed = tomllib.loads(payload)  # type: ignore[union-attr]
        if isinstance(parsed, dict):
            return parsed
        raise TypeError('Host env contract must parse as a TOML table.')
    return _parse_host_env_toml(payload, policy_path=policy_path)


def _parse_host_env_toml(payload: str, *, policy_path: Path) -> dict:
    """Parse the tracked host-env TOML contract with one minimal fallback parser."""
    host_env = {}
    current_section = ''
    pending_key = ''
    pending_lines = []
    for raw_line in payload.splitlines():
        line = raw_line.split('#', 1)[0].strip()
        if not line:
            continue
        if pending_key:
            pending_lines.append(line)
            if line.endswith(']'):
                host_env[pending_key] = _parse_toml_value('\n'.join(pending_lines))
                pending_key = ''
                pending_lines = []
            continue
        if line.startswith('[') and line.endswith(']'):
            current_section = line[1:-1].strip()
            continue
        if current_section != 'host_env':
            continue
        key, separator, raw_value = line.partition('=')
        if separator != '=':
            continue
        normalized_key = key.strip()
        normalized_value = raw_value.strip()
        if normalized_value.startswith('[') and not normalized_value.endswith(']'):
            pending_key = normalized_key
            pending_lines = [normalized_value]
            continue
        host_env[normalized_key] = _parse_toml_value(normalized_value)
    if pending_key:
        message = 'Host env contract has unterminated array for key {0}: {1}'.format(
            pending_key,
            policy_path,
        )
        raise RuntimeError(message)
    return {'host_env': host_env}


def _parse_toml_value(raw_value: str):
    """Parse one minimal TOML scalar or string-list value."""
    value = raw_value.strip().rstrip(',')
    try:
        return ast.literal_eval(value)
    except (SyntaxError, ValueError) as exc:
        message = 'Unsupported host env TOML value: {0}'.format(raw_value)
        raise RuntimeError(message) from exc


def _require_non_empty_string(value: object, *, key: str) -> str:
    """Return one non-empty string value."""
    message = '{0} must be a non-empty string.'.format(key)
    if not isinstance(value, str):
        raise TypeError(message)
    token = value.strip()
    if not token:
        raise RuntimeError(message)
    return token


def _require_string_tuple(value: object, *, key: str) -> Tuple[str, ...]:
    """Return one unique tuple of non-empty strings."""
    message = '{0} must be a non-empty list[str].'.format(key)
    if not isinstance(value, list):
        raise TypeError(message)
    items = []
    for index, item in enumerate(value):
        token = _require_non_empty_string(item, key='{0}[{1}]'.format(key, index))
        if token not in items:
            items.append(token)
    if not items:
        raise RuntimeError(message)
    return tuple(items)


def _optional_string_tuple(value: object, *, key: str) -> Tuple[str, ...]:
    """Return one optional tuple of unique non-empty strings."""
    if value is None:
        return ()
    if not isinstance(value, list):
        message = '{0} must be a list[str].'.format(key)
        raise TypeError(message)
    items = []
    for index, item in enumerate(value):
        token = _require_non_empty_string(item, key='{0}[{1}]'.format(key, index))
        if token not in items:
            items.append(token)
    return tuple(items)


def _resolve_relative_path(root: Path, token: str) -> Path:
    """Resolve one root-relative path token."""
    candidate = Path(token).expanduser()
    if candidate.is_absolute():
        return candidate.resolve()
    return (root / candidate).resolve()
