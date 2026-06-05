"""Governance, catalog metadata, and lineage example for A-share data."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.governance._catalog_access.runner import (
    _build_catalog_governance_payload_summary,
)

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return _build_catalog_governance_payload_summary()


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
