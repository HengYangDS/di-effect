"""Config loader dispatch utilities.

Responsibility: Build loader maps and dispatch config files by extension so resolution stays
explicit.
Usage: Use to assemble file loaders before dispatching config file loading.
Boundary: No parsing implementation.
"""

# ============================================================================
# Imports
# ============================================================================

import tomllib
from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.config.loaders.formats.dotenv import load_env_file
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping

# ============================================================================
# Public API
# ============================================================================


def build_config_loaders(
    *,
    include_defaults: bool = True,
    extra_loaders: Mapping[str, Callable[[str], Mapping[str, object]]] | None = None,
) -> dict[str, Callable[[str], Mapping[str, object]]]:
    """Return a loader registry for config file extensions."""
    loaders: dict[str, Callable[[str], Mapping[str, object]]] = {}
    if include_defaults:
        loaders.update(_DEFAULT_LOADERS)
    if extra_loaders:
        for ext, loader in extra_loaders.items():
            loaders[_normalize_extension(ext)] = _wrap_loader(loader)
    return loaders


def load_config_file(
    path: str,
    *,
    loaders: Mapping[str, Callable[[str], Mapping[str, object]]],
) -> dict[str, object]:
    """Load a config file by extension (.toml, .json, .env)."""
    if not isinstance(loaders, Mapping):
        raise TypeError(f"Config loaders must be a mapping, got {type(loaders).__name__}")
    ext = Path(path).suffix
    if not ext:
        raise ConfigError("Config file extension is required", path=path)
    loader = loaders.get(ext.lower())
    if loader is None:
        raise ConfigError(
            "Unsupported config file extension",
            path=path,
            extension=ext,
            supported=tuple(sorted(loaders)),
        )
    return dict(loader(path))


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_extension(extension: str) -> str:
    """Normalize extension."""
    ext = normalize_non_empty_str(extension, field="extension", lower=True)
    if not ext.startswith("."):
        ext = f".{ext}"
    return ext


def _wrap_loader(
    loader: Callable[[str], Mapping[str, object]],
) -> Callable[[str], Mapping[str, object]]:
    """Wrap loaders to return a concrete dict for consistency."""

    def _wrapped(path: str) -> Mapping[str, object]:
        return dict(loader(path))

    return _wrapped


def _load_toml(path: str) -> Mapping[str, object]:
    """Read one TOML file with the standard library."""
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


# ============================================================================
# Module State
# ============================================================================

_DEFAULT_LOADERS: Sequence[tuple[str, Callable[[str], Mapping[str, object]]]] = (
    (".json", load_json_mapping),
    (".toml", _load_toml),
    (".env", load_env_file),
)
