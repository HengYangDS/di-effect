"""Single host-development environment contract helpers.

Responsibility: load the tracked host env contract and related baseline files.
Usage: import from stdlib-safe bootstrap scripts before repo deps are installed.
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

from di_effect_stdlib.config.loaders.files import load_toml_mapping
from di_effect_stdlib.io.text import read_text_lines

# ============================================================================
# Types and Constants
# ============================================================================

HOST_ENV_CONTRACT_REL_PATH = Path('.config') / 'tooling' / 'repo' / 'host_env.toml'
_CONDA_ENV_NAME_RE = re.compile(r'^name\s*:\s*(?P<value>.+?)\s*$')
_CONDA_PYTHON_RE = re.compile(r'^\s*-\s*python\s*=\s*(?P<value>[^\s#]+)')


class HostEnvContract(NamedTuple):
    """Resolved host environment contract payload.

    Attributes:
        root (Path): Repository root.
        policy_path (Path): Path to the contract file.
        env_name (str): Tracked environment name.
        python_version (str): Tracked Python version.
        environment_file (Path): Path to environment.yml.
        requirements_group (str): Tracked requirements group.
        manager_candidates (Tuple[str, ...]): Supported environment managers.
        forbidden_local_env_paths (Tuple[Path, ...]): Paths that MUST NOT be used.
    """

    root: Path
    policy_path: Path
    env_name: str
    python_version: str
    environment_file: Path
    requirements_group: str
    manager_candidates: Tuple[str, ...]
    forbidden_local_env_paths: Tuple[Path, ...]


class CondaEnvironmentBaseline(NamedTuple):
    """Minimal baseline extracted from the tracked conda environment file.

    Attributes:
        path (Path): Path to environment.yml.
        name (str): Extracted environment name.
        python_version (str): Extracted Python version.
    """

    path: Path
    name: str
    python_version: str


# ============================================================================
# Helpers
# ============================================================================


def _resolve_repo_root(start: Optional[Path] = None) -> Path:
    """Resolve the repository root from one starting path.

    Args:
        start (Optional[Path]): Starting directory.

    Returns:
        Path: Resolved repository root.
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


def _load_host_env_contract(root: Optional[Path] = None) -> HostEnvContract:
    """Load and validate the tracked host-development environment contract.

    Args:
        root (Optional[Path]): Repository root.

    Returns:
        HostEnvContract: Resolved contract payload.

    Raises:
        RuntimeError: If the contract file is missing.
        TypeError: If the contract format is invalid.
    """
    resolved_root = _resolve_contract_root(root)
    policy_path = (resolved_root / HOST_ENV_CONTRACT_REL_PATH).resolve()
    if not policy_path.is_file():
        message = 'Host env contract not found: {0}'.format(policy_path)
        raise RuntimeError(message)
    payload = load_toml_mapping(policy_path)
    if not isinstance(payload, dict):
        raise TypeError('Host env contract must parse as a TOML table.')
    raw_host_env = payload.get('host_env')
    if not isinstance(raw_host_env, dict):
        message = 'Host env contract missing [host_env] table: {0}'.format(policy_path)
        raise TypeError(message)
    env_name = _require_non_empty_string(raw_host_env.get('name'), key='host_env.name')
    python_version = _require_non_empty_string(
        raw_host_env.get('python'),
        key='host_env.python',
    )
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


def _default_ide_sdk_name(contract: HostEnvContract) -> str:
    """Return the canonical PyCharm SDK name for the host environment.

    Args:
        contract (HostEnvContract): Host environment contract.

    Returns:
        str: SDK name string.
    """
    return 'Python {0} ({1})'.format(contract.python_version, contract.env_name)


def _load_conda_environment_baseline(contract: HostEnvContract) -> CondaEnvironmentBaseline:
    """Extract the tracked conda env name and Python version from environment.yml.

    Args:
        contract (HostEnvContract): Host environment contract.

    Returns:
        CondaEnvironmentBaseline: Extracted baseline.

    Raises:
        RuntimeError: If the environment file is missing or invalid.
    """
    path = contract.environment_file
    if not path.is_file():
        message = 'Tracked conda environment file not found: {0}'.format(path)
        raise RuntimeError(message)
    name = ''
    python_version = ''
    for raw_line in read_text_lines(path):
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


def _normalize_python_minor(version: str) -> str:
    """Normalize one Python version string to major.minor form.

    Args:
        version (str): Full version string.

    Returns:
        str: Normalized major.minor string.
    """
    token = str(version or '').strip()
    parts = token.split('.')
    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
        return '{0}.{1}'.format(parts[0], parts[1])
    return token


def _resolve_contract_root(root: Optional[Path]) -> Path:
    """Resolve the effective root for the host-env contract lookup.

    Args:
        root (Optional[Path]): Starting directory.

    Returns:
        Path: Resolved contract root.
    """
    if root is None:
        return _resolve_repo_root()
    candidate = Path(root).expanduser().resolve()
    if candidate.is_file():
        candidate = candidate.parent
    direct_policy = (candidate / HOST_ENV_CONTRACT_REL_PATH).resolve()
    if direct_policy.is_file():
        return candidate
    return _resolve_repo_root(candidate)


def _require_non_empty_string(value, *, key):  # noqa: ANN001
    """Return one non-empty string value.

    Args:
        value: Candidate value to validate.
        key: Error label used in validation messages.

    Returns:
        str: Trimmed non-empty string value.

    Raises:
        TypeError: If the value is not a string.
        RuntimeError: If the value is empty after trimming.
    """
    message = '{0} must be a non-empty string.'.format(key)
    if not isinstance(value, str):
        raise TypeError(message)
    token = value.strip()
    if not token:
        raise RuntimeError(message)
    return token


def _require_string_tuple(value, *, key):  # noqa: ANN001
    """Return one unique tuple of non-empty strings.

    Args:
        value: Candidate list payload to validate.
        key: Error label used in validation messages.

    Returns:
        Tuple[str, ...]: Unique non-empty string values preserving source order.

    Raises:
        TypeError: If the payload is not ``list[str]``.
        RuntimeError: If the resulting tuple is empty.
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


def _optional_string_tuple(value, *, key):  # noqa: ANN001
    """Return one optional tuple of unique non-empty strings.

    Args:
        value: Candidate optional list payload.
        key: Error label used in validation messages.

    Returns:
        Tuple[str, ...]: Unique non-empty string values preserving source order.

    Raises:
        TypeError: If the payload is not ``None`` or ``list[str]``.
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
        root (Path): Repository root used for relative path resolution.
        token (str): Candidate absolute or root-relative path token.

    Returns:
        Path: Resolved absolute path.
    """
    candidate = Path(token).expanduser()
    if candidate.is_absolute():
        return candidate.resolve()
    return (root / candidate).resolve()


def __getattr__(name: str):
    """Expose stable host-env helper names without public script helper defs."""
    if name == 'resolve_repo_root':
        return _resolve_repo_root
    if name == 'load_host_env_contract':
        return _load_host_env_contract
    if name == 'default_ide_sdk_name':
        return _default_ide_sdk_name
    if name == 'load_conda_environment_baseline':
        return _load_conda_environment_baseline
    if name == 'normalize_python_minor':
        return _normalize_python_minor
    raise AttributeError(name)


# ============================================================================
# Module State
# ============================================================================

globals()['resolve_repo_root'] = _resolve_repo_root
globals()['load_host_env_contract'] = _load_host_env_contract
globals()['default_ide_sdk_name'] = _default_ide_sdk_name
globals()['load_conda_environment_baseline'] = _load_conda_environment_baseline
globals()['normalize_python_minor'] = _normalize_python_minor
