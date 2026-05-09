"""Pipeline plan rendering helpers.

Responsibility: Render pipeline graph structure into text formats for diagnostics.
Usage: Import from tests, examples, or visualization helpers.
Boundary: Rendering only; no compilation or execution behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple
from typing import cast

from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Public API
# ============================================================================


def export_mermaid(spec: PipelineSpec) -> str:
    """Export a PipelineSpec as a Mermaid flowchart."""
    graph_projection = spec.graph_projection()
    lines = ['flowchart TD']
    for name in cast(Tuple[str, ...], graph_projection['order']):
        lines.append(f'    {name}')
    for upstream, downstream in cast(Tuple[Tuple[str, str], ...], graph_projection['edges']):
        lines.append(f'    {upstream} --> {downstream}')
    return '\n'.join(lines)
