"""Config mapping file helpers for tooling workflows.

Responsibility: Load mapping config files and resolve nested sections.
Usage: Call load_config_mapping/resolve_config_section in CLI flows.
Boundary: Prefer TOML for repo config; JSON remains tool-native/backward-compatible only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Union

from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import load_toml_file

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'default_config_loaders',
    'load_config_mapping',
    'resolve_config_path',
    'resolve_config_section',
]

# ============================================================================
# Types and Constants
# ============================================================================

_CONFIG_LOADERS = {
    '.json': load_json_mapping,
    '.toml': load_toml_file,
    '.tml': load_toml_file,
}

# ============================================================================
# Public API
# ============================================================================


def default_config_loaders() -> Dict[str, Callable[[str], Mapping[str, object]]]:
    """Return the default config loader mapping.

    Returns:
        Dict[str, Callable[[str], Mapping[str, object]]]: Loader mapping by extension.
    """
    return dict(_CONFIG_LOADERS)


def resolve_config_path(raw: Union[str, Path], *, base: Optional[Path] = None) -> Path:
    """Resolve a config path with an optional base directory.

    Args:
        raw (Union[str, Path]): Raw config path input.
        base (Optional[Path]): Base directory for relative paths.

    Returns:
        Path: Resolved config path.
    """
    path = Path(raw).expanduser()
    if path.is_absolute() or base is None:
        return path
    return (base / path).resolve()


def resolve_config_section(data: Mapping[str, Any], section: Optional[str]) -> Dict[str, Any]:
    """Resolve a config section from a mapping.

    Args:
        data (Mapping[str, Any]): Parsed config mapping.
        section (Optional[str]): Dot-delimited section path.

    Returns:
        Dict[str, Any]: Mapping for the resolved section.

    Raises:
        ConfigError: If the requested section is missing or not a mapping.
    """
    if not section:
        if isinstance(data, Mapping):
            return dict(data)
        raise ConfigError('Config file must contain a mapping at the top level.')
    current: Any = data
    for part in section.split('.'):
        if not isinstance(current, Mapping) or part not in current:
            raise ConfigError(f'Config section not found: {section}', section=section)
        current = current[part]
    if not isinstance(current, Mapping):
        raise ConfigError(f'Config section {section!r} must be a mapping.', section=section)
    return dict(current)


def load_config_mapping(
    path: Optional[Union[str, Path]],
    *,
    section: Optional[str],
    base: Optional[Path] = None,
    loaders: Optional[Mapping[str, Callable[[str], Mapping[str, object]]]] = None,
) -> Dict[str, Any]:
    """Load a config file into a mapping and resolve a section.

    Args:
        path (Optional[Union[str, Path]]): Config file path.
        section (Optional[str]): Optional config section path.
        base (Optional[Path]): Base directory for relative paths.
        loaders (Optional[Mapping[str, Callable[[str], Mapping[str, object]]]]): Loader overrides.

    Returns:
        Dict[str, Any]: Mapping of config values.

    Raises:
        ConfigError: If the file extension is unsupported.
    """
    if not path:
        return {}
    config_path = resolve_config_path(path, base=base)
    suffix = config_path.suffix.lower()
    loader_map = _normalize_loaders(loaders or _CONFIG_LOADERS)
    loader = loader_map.get(suffix)
    if loader is None:
        raise ConfigError(
            'Unsupported config file extension',
            path=str(config_path),
            extension=suffix,
            supported=tuple(sorted(loader_map)),
        )
    format_name = _config_format_name(suffix)
    try:
        data = loader(str(config_path))
    except OSError as exc:
        message = 'Failed to read {0} config file'.format(format_name)
        raise ConfigError(
            message,
            path=str(config_path),
        ) from exc
    except TypeError as exc:
        message = '{0} config file must contain a mapping'.format(format_name)
        raise ConfigError(
            message,
            path=str(config_path),
        ) from exc
    except (UnicodeDecodeError, ValueError) as exc:
        message = 'Failed to parse {0} config file'.format(format_name)
        raise ConfigError(
            message,
            path=str(config_path),
        ) from exc
    return resolve_config_section(data, section)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_extension(extension: str) -> str:
    """Normalize a file extension.

    Args:
        extension (str): File extension.

    Returns:
        str: Normalized extension (dot-prefixed, lower-case).

    Raises:
        ConfigError: If the extension is empty after normalization.
    """
    if not extension:
        raise ConfigError('Config file extension is required')
    ext = extension.strip().lower()
    if not ext:
        raise ConfigError('Config file extension is required')
    if not ext.startswith('.'):
        ext = '.{0}'.format(ext)
    return ext


def _config_format_name(extension: str) -> str:
    """Return one display name for a config file extension."""
    if extension == '.json':
        return 'JSON'
    if extension in ('.toml', '.tml'):
        return 'TOML'
    return extension.lstrip('.').upper() or 'CONFIG'


def _normalize_loaders(
    loaders: Mapping[str, Callable[[str], Mapping[str, object]]],
) -> Dict[str, Callable[[str], Mapping[str, object]]]:
    """Normalize loader extensions to dot-prefixed lower-case keys.

    Args:
        loaders (Mapping[str, Callable[[str], Mapping[str, object]]]): Loader mapping.

    Returns:
        Dict[str, Callable[[str], Mapping[str, object]]]: Normalized loader mapping.
    """
    normalized: Dict[str, Callable[[str], Mapping[str, object]]] = {}
    for ext, loader in loaders.items():
        normalized[_normalize_extension(ext)] = loader
    return normalized
