"""Single host-development environment contract helpers.

Responsibility: load the tracked host env contract and related baseline files.
Usage: import from bootstrap-sensitive host environment flows.
Boundary: file reads only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CondaEnvironmentBaseline',
    'EnvironmentBaseline',
    'HostEnvContract',
    'default_ide_sdk_name',
    'load_conda_environment_baseline',
    'load_environment_baseline',
    'load_host_env_contract',
    'load_pixi_environment_baseline',
    'normalize_python_minor',
    'resolve_repo_root',
]

# ============================================================================
# Types and Constants
# ============================================================================

HOST_ENV_CONTRACT_REL_PATH = Path('.config') / 'tooling' / 'repo' / 'host_env.toml'
_CONDA_ENV_NAME_RE = re.compile(r'^name\s*:\s*(?P<value>.+?)\s*$')
_CONDA_PYTHON_RE = re.compile(r'^\s*-\s*python\s*=\s*(?P<value>[^\s#]+)')
_PYTHON_MINOR_PARTS = 2


class HostEnvContract(NamedTuple):
    """Resolved host environment contract payload.

    Attributes:
        root (Path): The repository root.
        policy_path (Path): Path to the host env contract file.
        env_name (str): The expected conda environment name.
        python_version (str): The expected Python version string.
        environment_file (Path): Path to the environment.yml file.
        requirements_group (str): The requirements group name.
        manager_candidates (Tuple[str, ...]): Supported manager tool names.
        forbidden_local_env_paths (Tuple[Path, ...]): Deprecated env paths to remove.
    """

    root: Path
    policy_path: Path
    env_name: str
    python_version: str
    environment_file: Path
    requirements_group: str
    manager_candidates: Tuple[str, ...]
    forbidden_local_env_paths: Tuple[Path, ...]


class EnvironmentBaseline(NamedTuple):
    """Minimal baseline extracted from the tracked environment file (conda or pixi).

    Attributes:
        path (Path): Path to the environment configuration file.
        name (str): The environment name from the file.
        python_version (str): The Python version from the file.
    """

    path: Path
    name: str
    python_version: str


class CondaEnvironmentBaseline(NamedTuple):
    """Minimal baseline extracted from the tracked conda environment file.

    (DEPRECATED: use EnvironmentBaseline instead).

    Attributes:
        path (Path): Path to the environment.yml file.
        name (str): The environment name from the file.
        python_version (str): The Python version from the file.
    """

    path: Path
    name: str
    python_version: str


# ============================================================================
# Public API
# ============================================================================


def resolve_repo_root(start: Optional[Path] = None) -> Path:
    """Resolve the repository root from one starting path.

    Args:
        start (Optional[Path]): Optional starting path for search.

    Returns:
        Path: The resolved repository root.
    """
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
    """Load and validate the tracked host-development environment contract.

    Args:
        root (Optional[Path]): Optional repository root override.

    Returns:
        HostEnvContract: The resolved host environment contract.

    Raises:
        RuntimeError: When the contract file is missing or invalid.
        TypeError: When the contract metadata has an invalid structure.
    """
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
    """Return the canonical PyCharm SDK name for the host environment.

    Args:
        contract (HostEnvContract): The host environment contract.

    Returns:
        str: The canonical SDK name.
    """
    return 'Python {0} ({1})'.format(contract.python_version, contract.env_name)


def load_environment_baseline(contract: HostEnvContract) -> EnvironmentBaseline:
    """Extract the tracked env name and Python version from the environment file.

    Args:
        contract (HostEnvContract): The host environment contract.

    Returns:
        EnvironmentBaseline: The extracted environment baseline.
    """
    if contract.environment_file.suffix == '.toml' or contract.environment_file.name == 'pixi.toml':
        return load_pixi_environment_baseline(contract)
    conda = load_conda_environment_baseline(contract)
    return EnvironmentBaseline(
        path=conda.path,
        name=conda.name,
        python_version=conda.python_version,
    )


def load_pixi_environment_baseline(contract: HostEnvContract) -> EnvironmentBaseline:
    """Extract the tracked pixi env name and Python version from pixi.toml.

    Args:
        contract (HostEnvContract): The host environment contract.

    Returns:
        EnvironmentBaseline: The extracted environment baseline.

    Raises:
        RuntimeError: When the pixi file is missing or incomplete.
        TypeError: When the pixi file structure is invalid.
    """
    path = contract.environment_file
    if not path.is_file():
        message = 'Tracked pixi environment file not found: {0}'.format(path)
        raise RuntimeError(message)
    payload = _load_host_env_mapping(path)
    project = payload.get('project')
    if not isinstance(project, dict):
        message = 'Pixi environment baseline missing [project] table: {0}'.format(path)
        raise TypeError(message)
    name = str(project.get('name') or '').strip()
    if not name:
        message = 'Pixi environment baseline missing project name: {0}'.format(path)
        raise RuntimeError(message)
    dependencies = payload.get('dependencies')
    if not isinstance(dependencies, dict):
        message = 'Pixi environment baseline missing [dependencies] table: {0}'.format(path)
        raise TypeError(message)
    python_spec = str(dependencies.get('python') or '').strip()
    if not python_spec:
        message = 'Pixi environment baseline missing python spec: {0}'.format(path)
        raise RuntimeError(message)
    # Extract version from spec like "3.12.*" or ">=3.12"
    python_version = (
        python_spec.replace('=', '').replace('>', '').replace('<', '').replace('*', '').strip()
    )
    if python_version.endswith('.'):
        python_version = python_version[:-1]
    return EnvironmentBaseline(path=path, name=name, python_version=python_version)


def load_conda_environment_baseline(contract: HostEnvContract) -> CondaEnvironmentBaseline:
    """Extract the tracked conda env name and Python version from environment.yml.

    Args:
        contract (HostEnvContract): The host environment contract.

    Returns:
        CondaEnvironmentBaseline: The extracted environment baseline.

    Raises:
        RuntimeError: When the environment file is missing or incomplete.
    """
    from di_effect_stdlib.io.text import read_lines

    path = contract.environment_file
    if not path.is_file():
        message = 'Tracked conda environment file not found: {0}'.format(path)
        raise RuntimeError(message)
    name = ''
    python_version = ''
    for raw_line in read_lines(path):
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
    """Normalize one Python version string to major.minor form.

    Args:
        version (str): The Python version string.

    Returns:
        str: The major.minor version string.
    """
    token = str(version or '').strip()
    parts = token.split('.')
    if len(parts) >= _PYTHON_MINOR_PARTS and parts[0].isdigit() and parts[1].isdigit():
        return '{0}.{1}'.format(parts[0], parts[1])
    return token


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_contract_root(root: Optional[Path]) -> Path:
    """Resolve the effective root for the host-env contract lookup.

    Args:
        root (Optional[Path]): Optional starting path.

    Returns:
        Path: The resolved contract lookup root.
    """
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
    """Load the host env contract TOML into one Python mapping.

    Args:
        policy_path (Path): Path to the TOML contract file.

    Returns:
        dict: The loaded contract mapping.
    """
    from di_effect_stdlib.config.loaders.files import load_toml_mapping

    return load_toml_mapping(policy_path)


def _require_non_empty_string(value: object, *, key: str) -> str:
    """Return one non-empty string value.

    Args:
        value (object): The value to validate.
        key (str): The key name for error reporting.

    Returns:
        str: The validated non-empty string.

    Raises:
        TypeError: When the value is not a string.
        RuntimeError: When the string is empty.
    """
    message = '{0} must be a non-empty string.'.format(key)
    if not isinstance(value, str):
        raise TypeError(message)
    token = value.strip()
    if not token:
        raise RuntimeError(message)
    return token


def _require_string_tuple(value: object, *, key: str) -> Tuple[str, ...]:
    """Return one unique tuple of non-empty strings.

    Args:
        value (object): The value to validate.
        key (str): The key name for error reporting.

    Returns:
        Tuple[str, ...]: The validated string tuple.

    Raises:
        TypeError: When the value is not a list.
        RuntimeError: When the list is empty.
    """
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
    """Return one optional tuple of unique non-empty strings.

    Args:
        value (object): The value to validate.
        key (str): The key name for error reporting.

    Returns:
        Tuple[str, ...]: The validated string tuple, or an empty tuple.

    Raises:
        TypeError: When the value is provided but is not a list.
    """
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
    """Resolve one root-relative path token.

    Args:
        root (Path): The repository root.
        token (str): The relative path string.

    Returns:
        Path: The resolved absolute path.
    """
    candidate = Path(token).expanduser()
    if candidate.is_absolute():
        return candidate.resolve()
    return (root / candidate).resolve()
