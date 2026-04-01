"""MCP runtime adapters for work-provider runtime probes.

Responsibility: Re-export work-provider runtime probe helpers through the MCP runtime layer.
Usage: Import from `di_effect_tooling.mcp.cli` when doctor flows need provider runtime details.
Boundary: Delegates probing behavior to `di_effect_tooling.work_tracking.runtime_probe`.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_tooling.work_tracking.runtime_probe import (
    render_work_provider_runtime_probe_summary as _render_work_provider_runtime_probe_summary,
)
from di_effect_tooling.work_tracking.runtime_probe import (
    resolve_work_provider_runtime_probe as _resolve_work_provider_runtime_probe,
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
):
    """Return one work-provider runtime probe payload via the MCP runtime layer."""
    return _resolve_work_provider_runtime_probe(
        provider,
        environ=environ,
        timeout_seconds=timeout_seconds,
    )


def render_work_provider_runtime_probe_summary(payload: Mapping[str, object]) -> str:
    """Render one work-provider runtime probe summary via the MCP runtime layer."""
    return _render_work_provider_runtime_probe_summary(payload)
