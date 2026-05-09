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

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_stdlib.config.loaders.dispatch import build_config_loaders
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping

# ============================================================================
# Types and Constants
# ============================================================================

_TOOLING_DEFAULT_LOADER_SUFFIXES = frozenset({'.json', '.toml'})
_TOOLING_EXTRA_LOADERS = {'.tml': load_toml_mapping}

# ============================================================================
# Public API
# ============================================================================


def resolve_config_path(raw: Union[str, Path], *, base: Optional[Path] = None) -> Path:
    """Resolve a config path with an optional base directory."""
    path = Path(raw).expanduser()
    if path.is_absolute() or base is None:
        return path
    return (base / path).resolve()


def resolve_config_section(data: Mapping[str, Any], section: Optional[str]) -> Dict[str, Any]:
    """Resolve a config section from a mapping."""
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
    """Load a config file into a mapping and resolve a section."""
    if not path:
        return {}
    config_path = resolve_config_path(path, base=base)
    suffix = config_path.suffix.lower()
    loader_map = _build_loader_map(loaders)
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
        message = f'Failed to read {format_name} config file'
        raise ConfigError(
            message,
            path=str(config_path),
        ) from exc
    except TypeError as exc:
        message = f'{format_name} config file must contain a mapping'
        raise ConfigError(
            message,
            path=str(config_path),
        ) from exc
    except (UnicodeDecodeError, ValueError) as exc:
        message = f'Failed to parse {format_name} config file'
        raise ConfigError(
            message,
            path=str(config_path),
        ) from exc
    return resolve_config_section(data, section)


# ============================================================================
# Private Helpers
# ============================================================================


def _config_format_name(extension: str) -> str:
    if extension == '.json':
        return 'JSON'
    if extension in ('.toml', '.tml'):
        return 'TOML'
    return extension.lstrip('.').upper() or 'CONFIG'


def _build_loader_map(
    loaders: Optional[Mapping[str, Callable[[str], Mapping[str, object]]]],
) -> Dict[str, Callable[[str], Mapping[str, object]]]:
    if loaders is None:
        resolved_defaults = build_config_loaders()
        loader_map = {
            suffix: resolved_defaults[suffix] for suffix in _TOOLING_DEFAULT_LOADER_SUFFIXES
        }
        loader_map.update(_TOOLING_EXTRA_LOADERS)
        return loader_map
    return build_config_loaders(include_defaults=False, extra_loaders=loaders)
