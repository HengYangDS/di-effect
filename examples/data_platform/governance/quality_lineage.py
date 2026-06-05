"""Data-platform quality and lineage example.

Responsibility:
    Build data-map, lineage, and quality payloads for A-share daily data.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.governance.quality_lineage``.
Boundary:
    Governance payload proof only; optional quality backends are observed as availability facts.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.governance._quality_lineage.runner import _run_quality_lineage_reference

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _run_quality_lineage_reference()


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
