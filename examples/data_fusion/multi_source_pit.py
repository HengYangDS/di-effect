"""Multi-source fusion -> CDC/PIT zipper PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_fusion._multi_source_pit.runner import _build_multi_source_pit_payload

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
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
