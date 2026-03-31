"""MCP runtime wrappers for work-provider runtime probes.

Responsibility: Expose work-provider runtime probe helpers through the MCP runtime layer.
Usage: Import from MCP CLI/reporting code instead of depending on work-tracking modules directly.
Boundary: Delegates to work-tracking runtime probes; performs no extra I/O itself.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_tooling.work_tracking.runtime_probe import (
    render_work_provider_runtime_probe_summary as _render_runtime_probe_summary,
)
from di_effect_tooling.work_tracking.runtime_probe import (
    resolve_work_provider_runtime_probe as _resolve_runtime_probe,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'render_work_provider_runtime_probe_summary',
    'resolve_work_provider_runtime_probe',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_work_provider_runtime_probe(
    provider: Optional[str] = None,
    *,
    environ: Optional[Mapping[str, str]] = None,
    timeout_seconds: float = 1.0,
) -> Dict[str, object]:
    """Return the normalized runtime probe payload for one work provider."""
    return _resolve_runtime_probe(
        provider,
        environ=environ,
        timeout_seconds=timeout_seconds,
    )


def render_work_provider_runtime_probe_summary(payload: Mapping[str, object]) -> str:
    """Return the human-facing runtime probe summary for one payload."""
    return _render_runtime_probe_summary(payload)
