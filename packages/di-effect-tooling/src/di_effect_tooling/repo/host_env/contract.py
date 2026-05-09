"""Single host-development environment contract helpers.

Responsibility: load the tracked host-env contract and related Pixi baseline files.
Usage: import from bootstrap-sensitive host environment flows.
Boundary: file reads only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_HOST_ENV_CONTRACT_REL_PATH = Path('.config') / 'tooling' / 'repo' / 'host_env.toml'
_PYTHON_MINOR_PARTS = 2
_PYTHON_MINOR_RE = re.compile(r'(?P<major>\d+)\.(?P<minor>\d+)')
DEFAULT_ALLOWED_REPO_ROOT_UV_TOOL_COMMANDS = (
    'uvx',
    'uv tool',
    'uv pip compile',
    'uv pip sync',
    'uv pip install',
)
DEFAULT_FORBIDDEN_REPO_ROOT_UV_PROJECT_COMMANDS = (
    'uv run',
    'uv sync',
    'uv lock',
    'uv add',
    'uv remove',
    'uv venv',
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class HostEnvContract:
    """Resolved host environment contract payload."""

    root: Path
    policy_path: Path
    manager: str
    workspace_name: str
    env_name: str
    python_version: str
    manifest_path: Path
    lock_path: Path
    requirements_group: str
    forbidden_local_env_paths: Tuple[Path, ...]
    allowed_repo_root_uv_tool_commands: Tuple[str, ...] = DEFAULT_ALLOWED_REPO_ROOT_UV_TOOL_COMMANDS
    forbidden_repo_root_uv_project_commands: Tuple[str, ...] = (
        DEFAULT_FORBIDDEN_REPO_ROOT_UV_PROJECT_COMMANDS
    )


@frozen
class PixiEnvironmentBaseline:
    """Minimal baseline extracted from the tracked pixi workspace manifest."""

    path: Path
    lock_path: Path
    workspace_name: str
    environment_names: Tuple[str, ...]
    python_version: str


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
    policy_path = (resolved_root / _HOST_ENV_CONTRACT_REL_PATH).resolve()
    if not policy_path.is_file():
        message = f'Host env contract not found: {policy_path}'
        raise RuntimeError(message)
    payload = _load_toml_payload(policy_path)
    raw_host_env = payload.get('host_env')
    if not isinstance(raw_host_env, dict):
        message = f'Host env contract missing [host_env] table: {policy_path}'
        raise TypeError(message)
    host_env = mapping_or_empty(raw_host_env)
    manager = _require_non_empty_string(host_env.get('manager'), key='host_env.manager')
    if manager != 'pixi':
        message = f'Unsupported host env manager: {manager}. The host env authority must be pixi.'
        raise RuntimeError(message)
    manifest_token = _require_non_empty_string(
        host_env.get('manifest_path'),
        key='host_env.manifest_path',
    )
    env_name = _require_non_empty_string(host_env.get('environment'), key='host_env.environment')
    requirements_group = _require_non_empty_string(
        host_env.get('requirements_group'),
        key='host_env.requirements_group',
    )
    forbidden_paths = _optional_string_tuple(
        host_env.get('forbidden_local_env_paths'),
        key='host_env.forbidden_local_env_paths',
    )
    allowed_repo_root_uv_tool_commands = (
        _optional_string_tuple(
            host_env.get('allowed_repo_root_uv_tool_commands'),
            key='host_env.allowed_repo_root_uv_tool_commands',
        )
        or DEFAULT_ALLOWED_REPO_ROOT_UV_TOOL_COMMANDS
    )
    forbidden_repo_root_uv_project_commands = (
        _optional_string_tuple(
            host_env.get('forbidden_repo_root_uv_project_commands'),
            key='host_env.forbidden_repo_root_uv_project_commands',
        )
        or DEFAULT_FORBIDDEN_REPO_ROOT_UV_PROJECT_COMMANDS
    )
    manifest_path = _resolve_relative_path(resolved_root, manifest_token)
    baseline = _load_pixi_environment_baseline(manifest_path, env_name=env_name)
    return HostEnvContract(
        root=resolved_root,
        policy_path=policy_path,
        manager=manager,
        workspace_name=baseline.workspace_name,
        env_name=env_name,
        python_version=baseline.python_version,
        manifest_path=baseline.path,
        lock_path=baseline.lock_path,
        requirements_group=requirements_group,
        forbidden_local_env_paths=tuple(
            _resolve_relative_path(resolved_root, value) for value in forbidden_paths
        ),
        allowed_repo_root_uv_tool_commands=allowed_repo_root_uv_tool_commands,
        forbidden_repo_root_uv_project_commands=forbidden_repo_root_uv_project_commands,
    )


def load_pixi_environment_baseline(contract: HostEnvContract) -> PixiEnvironmentBaseline:
    """Extract the tracked pixi workspace baseline for the host environment."""
    return _load_pixi_environment_baseline(contract.manifest_path, env_name=contract.env_name)


def default_ide_sdk_name(contract: HostEnvContract) -> str:
    """Return the canonical PyCharm SDK name for the host environment."""
    return f'Python {contract.python_version} ({contract.workspace_name})'


def normalize_python_minor(version: str) -> str:
    """Normalize one Python version string to major.minor form."""
    token = str(version or '').strip()
    parts = token.split('.')
    if len(parts) >= _PYTHON_MINOR_PARTS and parts[0].isdigit() and parts[1].isdigit():
        return f'{parts[0]}.{parts[1]}'
    match = _PYTHON_MINOR_RE.search(token)
    if match is None:
        return token
    return '{}.{}'.format(match.group('major'), match.group('minor'))


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_contract_root(root: Optional[Path]) -> Path:
    if root is None:
        return resolve_repo_root()
    candidate = Path(root).expanduser().resolve()
    if candidate.is_file():
        candidate = candidate.parent
    direct_policy = (candidate / _HOST_ENV_CONTRACT_REL_PATH).resolve()
    if direct_policy.is_file():
        return candidate
    return resolve_repo_root(candidate)


def _load_pixi_environment_baseline(
    manifest_path: Path, *, env_name: str
) -> PixiEnvironmentBaseline:
    """Load one pixi workspace baseline from the tracked manifest."""
    payload = _load_pixi_manifest_payload(manifest_path)
    workspace_name = _extract_workspace_name(payload, manifest_path)
    environment_names = _extract_environment_names(payload, manifest_path)
    if env_name not in environment_names:
        message = f'Tracked pixi environment is missing: {env_name} in {manifest_path}'
        raise RuntimeError(message)
    return PixiEnvironmentBaseline(
        path=manifest_path.resolve(),
        lock_path=manifest_path.with_name('pixi.lock').resolve(),
        workspace_name=workspace_name,
        environment_names=tuple(environment_names),
        python_version=_extract_environment_python_version(
            payload, manifest_path, env_name=env_name
        ),
    )


def _load_pixi_manifest_payload(manifest_path: Path) -> Dict[str, object]:
    if not manifest_path.is_file():
        message = f'Tracked pixi manifest not found: {manifest_path}'
        raise RuntimeError(message)
    return _load_toml_payload(manifest_path)


def _load_toml_payload(path: Path) -> Dict[str, object]:
    from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping

    return mapping_or_empty(load_toml_mapping(path))


def _extract_workspace_name(payload: Dict[str, object], manifest_path: Path) -> str:
    raw_workspace = mapping_or_empty(payload.get('workspace'))
    workspace_key = 'workspace'
    if not raw_workspace:
        raw_workspace = mapping_or_empty(payload.get('project'))
        workspace_key = 'project'
    if not raw_workspace:
        message = f'Pixi manifest missing [workspace] or [project] table: {manifest_path}'
        raise TypeError(message)
    return _require_non_empty_string(raw_workspace.get('name'), key=f'{workspace_key}.name')


def _extract_environment_names(
    payload: Dict[str, object],
    manifest_path: Path,
) -> Tuple[str, ...]:
    raw_environments = payload.get('environments')
    environment_names = ['default']
    if raw_environments is None:
        return tuple(environment_names)
    environments = mapping_or_empty(raw_environments)
    if not environments:
        message = f'Pixi manifest [environments] must be a table: {manifest_path}'
        raise TypeError(message)
    for name in environments:
        token = _require_non_empty_string(name, key='environments.<name>')
        if token not in environment_names:
            environment_names.append(token)
    return tuple(environment_names)


def _extract_environment_python_version(
    payload: Dict[str, object],
    manifest_path: Path,
    *,
    env_name: str,
) -> str:
    python_versions = []
    raw_dependencies = payload.get('dependencies')
    dependencies = mapping_or_empty(raw_dependencies)
    if raw_dependencies is not None and not dependencies:
        message = f'Pixi manifest [dependencies] must be a table: {manifest_path}'
        raise TypeError(message)
    feature_names, no_default_feature = _extract_environment_features(
        payload,
        manifest_path,
        env_name=env_name,
    )
    if dependencies and not no_default_feature:
        default_python = _extract_optional_python_version(dependencies, manifest_path)
        if default_python is not None:
            python_versions.append(('dependencies', default_python))
    for feature_name in feature_names:
        feature_dependencies = _extract_feature_dependencies(
            payload,
            manifest_path,
            feature_name=feature_name,
        )
        if feature_dependencies is None:
            continue
        feature_python = _extract_optional_python_version(feature_dependencies, manifest_path)
        if feature_python is not None:
            python_versions.append((f'feature.{feature_name}.dependencies', feature_python))
    if not python_versions:
        message = (
            f'Pixi manifest missing python dependency for environment {env_name}: {manifest_path}'
        )
        raise RuntimeError(message)
    expected_python = python_versions[0][1]
    if any(version != expected_python for _, version in python_versions[1:]):
        sources = ', '.join(source for source, _ in python_versions)
        message = f'Pixi manifest has conflicting python dependencies for environment {env_name}: {manifest_path} ({sources})'
        raise RuntimeError(message)
    return expected_python


def _extract_environment_features(
    payload: Dict[str, object],
    manifest_path: Path,
    *,
    env_name: str,
) -> Tuple[Tuple[str, ...], bool]:
    if env_name == 'default':
        return (), False
    raw_environments = payload.get('environments')
    if raw_environments is None:
        return (), False
    environments = mapping_or_empty(raw_environments)
    if not environments:
        message = f'Pixi manifest [environments] must be a table: {manifest_path}'
        raise TypeError(message)
    raw_environment = environments.get(env_name)
    if isinstance(raw_environment, list):
        return _optional_string_tuple(raw_environment, key=f'environments.{env_name}'), False
    if isinstance(raw_environment, dict):
        environment = mapping_or_empty(raw_environment)
        no_default_feature = environment.get('no-default-feature', False)
        if not isinstance(no_default_feature, bool):
            message = f'Pixi manifest environments.{env_name}.no-default-feature must be boolean: {manifest_path}'
            raise TypeError(message)
        return (
            _optional_string_tuple(
                environment.get('features'),
                key=f'environments.{env_name}.features',
            ),
            no_default_feature,
        )
    message = f'Pixi manifest environment must be a feature list or table: {manifest_path}'
    raise TypeError(message)


def _extract_feature_dependencies(
    payload: Dict[str, object],
    manifest_path: Path,
    *,
    feature_name: str,
) -> Optional[Dict[str, object]]:
    raw_features = payload.get('feature')
    if raw_features is None:
        return None
    features = mapping_or_empty(raw_features)
    if not features:
        message = f'Pixi manifest [feature] must be a table: {manifest_path}'
        raise TypeError(message)
    raw_feature = features.get(feature_name)
    if raw_feature is None:
        return None
    feature = mapping_or_empty(raw_feature)
    if not feature:
        message = f'Pixi manifest [feature.{feature_name}] must be a table: {manifest_path}'
        raise TypeError(message)
    raw_dependencies = feature.get('dependencies')
    if raw_dependencies is None:
        return None
    dependencies = mapping_or_empty(raw_dependencies)
    if not dependencies:
        message = (
            f'Pixi manifest [feature.{feature_name}.dependencies] must be a table: {manifest_path}'
        )
        raise TypeError(message)
    return dependencies


def _extract_optional_python_version(
    dependencies: Dict[str, object],
    manifest_path: Path,
) -> Optional[str]:
    raw_python = dependencies.get('python')
    if raw_python is None:
        return None
    return _extract_python_version(dependencies, manifest_path)


def _extract_python_version(dependencies: Dict[str, object], manifest_path: Path) -> str:
    """Return the normalized Python version from one pixi dependency table."""
    raw_python = dependencies.get('python')
    if raw_python is None:
        message = f'Pixi manifest missing python dependency: {manifest_path}'
        raise RuntimeError(message)
    if isinstance(raw_python, str):
        token = raw_python.strip()
    elif isinstance(raw_python, dict):
        python_dependency = mapping_or_empty(raw_python)
        token = _require_non_empty_string(
            python_dependency.get('version'), key='dependencies.python.version'
        )
    else:
        message = f'Pixi python dependency must be str or table: {manifest_path}'
        raise TypeError(message)
    normalized = normalize_python_minor(token)
    if normalized == token and not _PYTHON_MINOR_RE.search(token):
        message = f'Unable to normalize pixi Python dependency: {manifest_path} ({token})'
        raise RuntimeError(message)
    return normalized


def _require_non_empty_string(value: object, *, key: str) -> str:
    """Return one non-empty string value."""
    message = f'{key} must be a non-empty string.'
    if not isinstance(value, str):
        raise TypeError(message)
    token = value.strip()
    if not token:
        raise RuntimeError(message)
    return token


def _optional_string_tuple(value: object, *, key: str) -> Tuple[str, ...]:
    """Return one optional tuple of unique non-empty strings."""
    if value is None:
        return ()
    if not isinstance(value, list):
        message = f'{key} must be a list[str].'
        raise TypeError(message)
    items = []
    for index, item in enumerate(value):
        token = _require_non_empty_string(item, key=f'{key}[{index}]')
        if token not in items:
            items.append(token)
    return tuple(items)


def _resolve_relative_path(root: Path, token: str) -> Path:
    candidate = Path(token).expanduser()
    if candidate.is_absolute():
        return candidate.resolve()
    return (root / candidate).resolve()
