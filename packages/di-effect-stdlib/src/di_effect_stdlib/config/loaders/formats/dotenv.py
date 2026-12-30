"""Dotenv file helpers.

Responsibility: load environment-variable mappings from ``.env`` files.
Usage: import directly from this module for dotenv parsing behavior.
Boundary: dotenv parsing only.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.core import optional_available
from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_DOTENV

# ============================================================================
# Types and Constants
# ============================================================================

_DOTENV = stdlib_optional_dependency(DEPENDENCY_DOTENV)

# ============================================================================
# Public API
# ============================================================================


def load_env_file(
    path: str,
    *,
    dotenv_dependency: OptionalDependency | None = None,
) -> dict[str, str]:
    """Load a ``.env`` file into a mapping using ``python-dotenv`` when available."""
    active_dotenv = _DOTENV if dotenv_dependency is None else dotenv_dependency
    if not optional_available(active_dotenv):
        raise ConfigError(
            "python-dotenv is required to load .env files",
            path=path,
            dependency="python-dotenv",
        )
    try:
        dotenv = active_dotenv.require("load_env_file")
        values = dotenv.dotenv_values(path)
    except OSError as exc:
        raise ConfigError("Failed to read .env file", path=path) from exc
    except (AttributeError, RuntimeError, TypeError, ValueError) as exc:
        raise ConfigError("Failed to parse .env file", path=path) from exc
    return {key: value for key, value in values.items() if key and value is not None}
