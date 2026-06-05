"""Data-platform multi-source PIT fusion example.

Responsibility:
    Build a multi-source A-share daily bars payload that feeds CDC/PIT zipper outputs.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.fusion.multi_source_pit``.
Boundary:
    Fusion-to-PIT payload only; source systems, checkpoints, and sinks stay simulated.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.fusion._multi_source_pit.runner import _build_multi_source_pit_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_multi_source_pit_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.multi_source_pit',
        main(),
        keys=(
            'name',
            'steps',
            'edges',
            'rows_in',
            'cdc_events',
            'zipper_rows',
            'rows_out',
            'sinks_written',
            'faker_used',
        ),
        blocks=('mermaid',),
    )
