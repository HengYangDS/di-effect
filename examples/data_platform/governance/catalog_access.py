"""Data-platform catalog access example.

Responsibility:
    Build governance, catalog metadata, lineage, BI, and data API contract payloads.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.governance.catalog_access``.
Boundary:
    Catalog and lineage payload proof only; metadata portals stay outside default support.
"""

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


def main() -> dict[str, object]:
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
