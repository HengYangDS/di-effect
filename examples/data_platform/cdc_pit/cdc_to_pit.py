"""Data-platform CDC-to-PIT zipper example.

Responsibility:
    Build an RDBMS CDC to point-in-time zipper payload for A-share daily bars.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.cdc_pit.cdc_to_pit``.
Boundary:
    CDC/PIT graph payload only; source logs and sink writes stay simulated.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.cdc_pit._cdc_to_pit.runner import _build_cdc_pit_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_cdc_pit_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.cdc_to_pit',
        main(),
        keys=(
            'name',
            'steps',
            'edges',
            'rows_in',
            'zipper_rows',
            'rows_out',
            'sinks_written',
        ),
        blocks=('mermaid',),
    )
