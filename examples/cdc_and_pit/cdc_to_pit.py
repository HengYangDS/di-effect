"""RDBMS CDC -> PIT (zipper) PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.cdc_and_pit._cdc_to_pit.runner import _build_cdc_pit_payload

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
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
