"""Data map + lineage + quality engine PoC (A-share daily)."""

# ============================================================================
# Imports
# ============================================================================

from examples.governance_and_quality._quality_lineage.runner import _build_quality_lineage_payload
from examples.governance_and_quality._quality_lineage.runner import _run_quality_lineage_poc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_quality_lineage_payload',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _run_quality_lineage_poc()
    print('name:', payload['name'])
    print('datasets:', payload['datasets'])
    print('lineage_edges:', payload['lineage_edges'])
    print('quality_builtin_ok:', payload['quality']['builtin']['ok'])
    print('quality_ge_available:', payload['quality']['great_expectations']['available'])
    print('quality_soda_available:', payload['quality']['soda_core']['available'])
    print('artifacts_dir:', payload['artifacts_dir'])


if __name__ == '__main__':
    main()
