"""Stage 2 governance + catalog + lineage PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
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
# Helpers
# ============================================================================


def _emit_summary(payload: Dict[str, object]) -> None:
    """Emit a summary payload to console output.

    Args:
        payload: Summary payload to render.

    Notes:
        Private helper for example output.
    """
    output = ConsoleOutput('di-effect.examples.governance')
    output.payload(
        payload,
        (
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


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return _build_stage2_governance_payload_summary()


if __name__ == '__main__':
    _emit_summary(main())
