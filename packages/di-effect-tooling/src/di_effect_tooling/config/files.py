"""Config mapping file helpers for tooling workflows.

Responsibility: Load mapping config files and resolve nested sections.
Usage: Call load_config_mapping/resolve_config_section in CLI flows.
Boundary: Prefer TOML for repo config; JSON remains top-level tool-native machine mapping input only.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_stdlib.config.loaders.dispatch import build_config_loaders

# ============================================================================
# Types and Constants
# ============================================================================

_TOOLING_DEFAULT_LOADER_SUFFIXES = frozenset({'.json', '.toml'})

# ============================================================================
# Public API
# ============================================================================


def resolve_config_path(raw: str | Path, *, base: Path | None = None) -> Path:
    """Resolve a config path with an optional base directory."""
    path = Path(raw).expanduser()
    if path.is_absolute() or base is None:
        return path
    return (base / path).resolve()


def resolve_config_section(data: Mapping[str, Any], section: str | None) -> dict[str, Any]:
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
    path: str | Path | None,
    *,
    section: str | None,
    base: Path | None = None,
    loaders: Mapping[str, Callable[[str], Mapping[str, object]]] | None = None,
) -> dict[str, Any]:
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
    if section and suffix != '.toml':
        raise ConfigError(
            'Config sections are supported only for TOML config files',
            path=str(config_path),
            section=section,
            extension=suffix,
        )
    return resolve_config_section(data, section)


# ============================================================================
# Private Helpers
# ============================================================================


def _config_format_name(extension: str) -> str:
    if extension == '.json':
        return 'JSON'
    if extension == '.toml':
        return 'TOML'
    return extension.lstrip('.').upper() or 'CONFIG'


def _build_loader_map(
    loaders: Mapping[str, Callable[[str], Mapping[str, object]]] | None,
) -> dict[str, Callable[[str], Mapping[str, object]]]:
    if loaders is None:
        resolved_defaults = build_config_loaders()
        return {suffix: resolved_defaults[suffix] for suffix in _TOOLING_DEFAULT_LOADER_SUFFIXES}
    return build_config_loaders(include_defaults=False, extra_loaders=loaders)
