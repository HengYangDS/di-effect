"""Multi-source fusion PoC: A-share daily bars (RDBMS + CSV) -> DolphinDB + CSV."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_fusion._multi_source_fusion.runner import _build_multi_source_payload

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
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
