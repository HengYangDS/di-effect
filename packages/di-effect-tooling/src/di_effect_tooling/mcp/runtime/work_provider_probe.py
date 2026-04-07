"""MCP runtime adapters for work-provider runtime probes.

Responsibility: Re-export work-provider runtime probe helpers through the MCP runtime layer.
Usage: Import from `di_effect_tooling.mcp.cli` when doctor flows need provider runtime details.
Boundary: Delegates probing behavior to `di_effect_tooling.work_tracking.runtime_probe`.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

import di_effect_tooling.work_tracking.runtime_probe as runtime_probe  # noqa: PLR0402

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
    """Return one work-provider runtime probe payload via the MCP runtime layer.

    Args:
        provider (Optional[str]): Optional provider override.
        environ (Optional[Mapping[str, str]]): Optional environment mapping override.
        timeout_seconds (float): Timeout in seconds for local runtime probes.

    Returns:
        Dict[str, object]: Normalized runtime probe payload for the selected provider.
    """
    return runtime_probe.resolve_work_provider_runtime_probe(
        provider,
        environ=environ,
        timeout_seconds=timeout_seconds,
    )


def render_work_provider_runtime_probe_summary(payload: Mapping[str, object]) -> str:
    """Render one work-provider runtime probe summary via the MCP runtime layer.

    Args:
        payload (Mapping[str, object]): Runtime probe payload to summarize.

    Returns:
        str: Human-facing runtime probe summary line.
    """
    return runtime_probe.render_work_provider_runtime_probe_summary(payload)
