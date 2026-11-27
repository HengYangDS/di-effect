"""Default host/port helpers for runtime configuration.

Responsibility: Provide shared host/port defaults sourced from environment variables.
Usage: Use in config helpers that need consistent host/port fallbacks.
Boundary: Reads environment variables only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import cast

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_int

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_HOST_ENV = "DI_EFFECT_DEFAULT_HOST"
DEFAULT_BIND_HOST_ENV = "DI_EFFECT_DEFAULT_BIND_HOST"
DEFAULT_PORT_ENV = "DI_EFFECT_DEFAULT_PORT"
DEFAULT_BIND_HOST = "0.0.0.0"  # noqa: S104

# ============================================================================
# Public API
# ============================================================================


def resolve_default_host(default: str = "localhost") -> str:
    """Resolve the default host for client connections."""
    return cast("str", get_env(DEFAULT_HOST_ENV, default=default))


def resolve_default_bind_host(default: str = DEFAULT_BIND_HOST) -> str:
    """Resolve the default host for bind/listen endpoints."""
    return cast("str", get_env(DEFAULT_BIND_HOST_ENV, default=default))


def resolve_default_port(default: int) -> int:
    """Resolve the default port when a service-specific port is unset."""
    return get_env_int(DEFAULT_PORT_ENV, default=default)
