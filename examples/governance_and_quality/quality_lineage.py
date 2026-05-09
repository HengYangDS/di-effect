"""Data map + lineage + quality engine PoC (A-share daily)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.governance_and_quality._quality_lineage.runner import _run_quality_lineage_poc

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return _run_quality_lineage_poc()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    _payload = main()
    _quality = _payload['quality']
    emit_payload_summary(
        'di-effect.examples.quality_lineage',
        _payload,
        keys=('name', 'datasets', 'lineage_edges'),
        extra_items=(
            ('quality_builtin_ok', _quality['builtin']['ok']),
            ('quality_ge_available', _quality['great_expectations']['available']),
            ('quality_soda_available', _quality['soda_core']['available']),
            ('artifacts_dir', _payload['artifacts_dir']),
        ),
    )
