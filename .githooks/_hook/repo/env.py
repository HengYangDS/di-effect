"""Hook-safe env parsing and env-file helpers."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import cast

import _hook.repo.loading as repo_loading
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

_FALLBACKS = RuntimeNamespace(
    TOOLS_ENV_LOCAL_REL='.config/env/tools/.env.tools.local',
    TOOLS_ENV_EXAMPLE_REL='.config/env/tools/.env.tools.example',
)
_ENV_FILES_MODULE_NAME = 'di_effect_tooling.repo.env.files'
_ENV_PATHS_MODULE_NAME = 'di_effect_tooling.repo.env.paths'
_ENV_RESOLUTION_MODULE_NAME = 'di_effect_tooling.repo.env.resolution'

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _EnvRuntimeState:
    """Loaded env helper modules and fallback path projections."""

    env_files: object
    env_paths: object
    env_resolution: object
    tools_env_local_relative: Path
    tools_env_example_relative: Path


def _load_env_files_module() -> object:
    """Load canonical repo env-file helpers when available."""
    try:
        return repo_loading._load_repo_file_module(
            module_name='_hook_repo_env_files',
            import_name=_ENV_FILES_MODULE_NAME,
            failure_message=f'Failed to load repo env file helpers from {_ENV_FILES_MODULE_NAME}',
        )
    except ImportError:
        return None


def _load_env_paths_module() -> object:
    """Load canonical repo env-path helpers or fall back to local defaults."""
    try:
        return repo_loading._load_repo_file_module(
            module_name='_hook_repo_env_paths',
            import_name=_ENV_PATHS_MODULE_NAME,
            failure_message=f'Failed to load repo env path helpers from {_ENV_PATHS_MODULE_NAME}',
        )
    except ImportError:
        return _FALLBACKS


def _load_env_resolution_module() -> object:
    """Load canonical repo env-resolution helpers when available."""
    try:
        return repo_loading._load_repo_file_module(
            module_name='_hook_repo_env_resolution',
            import_name=_ENV_RESOLUTION_MODULE_NAME,
            failure_message=f'Failed to load repo env resolution helpers from {_ENV_RESOLUTION_MODULE_NAME}',
        )
    except ImportError:
        return None


def _build_env_runtime_state() -> _EnvRuntimeState:
    """Return loaded env helper modules plus fallback path projections."""
    env_files = _load_env_files_module()
    env_paths = _load_env_paths_module()
    env_resolution = _load_env_resolution_module()
    return _EnvRuntimeState(
        env_files=env_files,
        env_paths=env_paths,
        env_resolution=env_resolution,
        tools_env_local_relative=Path(
            getattr(
                env_paths,
                'TOOLS_ENV_LOCAL_REL_PATH',
                getattr(env_paths, 'TOOLS_ENV_LOCAL_REL', _FALLBACKS.TOOLS_ENV_LOCAL_REL),
            )
        ),
        tools_env_example_relative=Path(
            getattr(
                env_paths,
                'TOOLS_ENV_EXAMPLE_REL_PATH',
                getattr(env_paths, 'TOOLS_ENV_EXAMPLE_REL', _FALLBACKS.TOOLS_ENV_EXAMPLE_REL),
            )
        ),
    )


def _fallback_read_hook_text_lines(
    path: Path,
    *,
    encoding: str,
    errors: Optional[str],
) -> List[str]:
    """Read text lines locally when canonical text helpers cannot be imported."""
    payload = path.read_bytes()
    text = payload.decode(encoding, errors or 'strict')
    return text.splitlines()


def _string_env_map(raw: Optional[Mapping[str, str]]) -> Dict[str, str]:
    """Normalize one env mapping to string keys and values."""
    env = {}  # type: Dict[str, str]
    if raw is None:
        return env
    for key, value in raw.items():
        env[str(key)] = str(value)
    return env


def _fallback_merge_process_env(
    *,
    overrides: Optional[Mapping[str, str]] = None,
    defaults: Optional[Mapping[str, str]] = None,
    source_env: Optional[Mapping[str, str]] = None,
) -> Dict[str, str]:
    """Merge one process-env mapping without importing repo tooling at runtime."""
    env = _string_env_map(source_env if source_env is not None else os.environ)
    if overrides:
        env.update(_string_env_map(overrides))
    if defaults:
        for key, value in _string_env_map(defaults).items():
            env.setdefault(key, value)
    return env


def _fallback_load_env_file(path: Path) -> Dict[str, str]:
    """Parse one dotenv-like file without third-party dependencies."""
    values = {}  # type: Dict[str, str]
    if not path.exists():
        return values
    try:
        with repo_loading._load_stdlib_text_module().open_text(path) as handle:
            text = handle.read()
    except (ImportError, OSError):
        return values
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key.strip()] = value.strip()
    return values


def _fallback_resolve_tools_env_file(
    root: Path,
    *,
    tools_env_local_relative: Path,
    tools_env_example_relative: Path,
    env_file: Optional[str] = None,
) -> Optional[Path]:
    """Resolve the canonical tools env file with local-first fallback."""
    if env_file:
        candidate = Path(str(env_file)).expanduser()
        return candidate.resolve() if candidate.is_absolute() else (root / candidate).resolve()
    local = (root / tools_env_local_relative).resolve()
    if local.exists():
        return local
    example = (root / tools_env_example_relative).resolve()
    if example.exists():
        return example
    return None


def _load_env_file(path: Path) -> Dict[str, str]:
    """Load one dotenv-like file through canonical helpers with safe fallbacks."""
    loader = getattr(_ENV_RUNTIME.env_files, '_load_env_file', None)
    result = loader(path) if callable(loader) else _fallback_load_env_file(path)
    return cast(Dict[str, str], result)


def _merge_process_env(
    overrides: Optional[Mapping[str, str]] = None,
    *,
    defaults: Optional[Mapping[str, str]] = None,
    source_env: Optional[Mapping[str, str]] = None,
) -> Dict[str, str]:
    """Merge process env through canonical repo helpers with hook-local fallback."""
    merger = getattr(_ENV_RUNTIME.env_files, '_merge_process_env', None)
    if callable(merger):
        return cast(
            Dict[str, str],
            merger(overrides, defaults=defaults, source_env=source_env),
        )
    return _fallback_merge_process_env(
        overrides=overrides,
        defaults=defaults,
        source_env=source_env,
    )


def _resolve_tools_env_file(root: Path, env_file: Optional[str] = None) -> Optional[Path]:
    """Resolve the canonical tools env file through repo helpers with fallbacks."""
    resolver = getattr(_ENV_RUNTIME.env_resolution, '_resolve_tools_env_file', None)
    if callable(resolver):
        return cast(Optional[Path], resolver(root, env_file))
    return _fallback_resolve_tools_env_file(
        root,
        tools_env_local_relative=_ENV_RUNTIME.tools_env_local_relative,
        tools_env_example_relative=_ENV_RUNTIME.tools_env_example_relative,
        env_file=env_file,
    )


def _read_hook_text_lines(
    path: Path,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
) -> List[str]:
    """Read text lines for hooks via canonical helpers with local fallback."""
    kwargs = {'encoding': encoding}
    if errors is not None:
        kwargs['errors'] = errors
    try:
        text_module = repo_loading._load_stdlib_text_module()
    except ImportError:
        return _fallback_read_hook_text_lines(
            path,
            encoding=encoding,
            errors=errors,
        )
    read_lines = getattr(text_module, 'read_lines', None)
    if callable(read_lines):
        return list(read_lines(path, **kwargs))
    return _fallback_read_hook_text_lines(
        path,
        encoding=encoding,
        errors=errors,
    )


# ============================================================================
# Module State
# ============================================================================

_ENV_RUNTIME = _build_env_runtime_state()
