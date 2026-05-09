"""MCP runtime adapters for work-provider runtime probes.

Responsibility: Bridge work-provider runtime probe helpers through the MCP runtime layer.
Usage: Import from MCP runtime or doctor flows when provider runtime details are needed.
Boundary: Delegates probing behavior to `di_effect_tooling.work_tracking.runtime.probe`.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

import di_effect_tooling.work_tracking.runtime.probe as runtime_probe

# ============================================================================
# Public API
# ============================================================================


def resolve_work_provider_runtime_probe(
    provider: Optional[str] = None,
    *,
    environ: Optional[Mapping[str, str]] = None,
    timeout_seconds: float = 1.0,
) -> Dict[str, object]:
    """Return one work-provider runtime probe payload via the MCP runtime layer."""
    return runtime_probe.resolve_work_provider_runtime_probe(
        provider,
        environ=environ,
        timeout_seconds=timeout_seconds,
    )


def render_work_provider_runtime_probe_summary(payload: Mapping[str, object]) -> str:
    """Render one work-provider runtime probe summary via the MCP runtime layer."""
    return runtime_probe.render_work_provider_runtime_probe_summary(payload)
