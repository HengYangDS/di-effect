"""Data-platform multi-source fusion example.

Responsibility:
    Build an A-share daily bars fusion payload from RDBMS-shaped and CSV-shaped inputs.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.fusion.multi_source_fusion``.
Boundary:
    Fusion graph payload only; source connectors and sinks stay local doubles.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.fusion._multi_source_fusion.runner import _build_multi_source_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_multi_source_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.multi_source_fusion',
        main(),
        keys=(
            'name',
            'steps',
            'edges',
            'rows_in',
            'rows_fused',
            'rows_out',
            'sinks_written',
            'faker_used',
        ),
        blocks=('mermaid',),
    )
