"""Provider environment helpers for work-tracking task adapters.

Responsibility: Validate required provider environment values before building external task clients.
Usage: Import from provider adapter entrypoints that materialize external task clients.
Boundary: Environment validation only; no HTTP behavior, provider routing, or task rendering.
"""

# ============================================================================
# Imports
# ============================================================================

import os

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.work_tracking.runtime.env_contract.placeholders import (
    is_generic_placeholder_value,
)

# ============================================================================
# Public API
# ============================================================================


def required_env_value(name: str, *, provider: str) -> str:
    """Read one required non-placeholder environment variable."""
    raw = str(os.environ.get(name) or '').strip()
    if not raw or is_generic_placeholder_value(raw):
        raise ConfigError(
            'Task adapter provider environment is missing',
            key='provider',
            provider=provider,
            missing=name,
        )
    return raw
