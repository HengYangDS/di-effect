"""Stage 2 governance + catalog + lineage PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.governance._catalog_access.runner import (
    _build_stage2_governance_payload_summary,
)

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return _build_stage2_governance_payload_summary()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.governance',
        main(),
        keys=(
            'name',
            'catalog_entries',
            'lineage_edges',
            'datasets',
            'gold_datasets',
            'bi_contract',
            'data_api_contract',
            'openlineage',
        ),
    )
