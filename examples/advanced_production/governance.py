"""Stage 2 governance + catalog + lineage PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

from examples.advanced_production._governance.pipeline import build_stage2_governance_spec
from examples.advanced_production._governance.runner import _build_stage2_governance_payload_summary

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_stage2_governance_payload_summary',
    'build_stage2_governance_spec',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_stage2_governance_payload_summary()
    print('name:', payload['name'])
    print('catalog_entries:', payload['catalog_entries'])
    print('lineage_edges:', payload['lineage_edges'])
    print('datasets:', payload['datasets'])
    print('gold_datasets:', payload['gold_datasets'])
    print('bi_contract:', payload['bi_contract'])
    print('data_api_contract:', payload['data_api_contract'])
    print('openlineage:', payload['openlineage'])


if __name__ == '__main__':
    main()
