"""Data map + lineage + quality engine PoC (A-share daily)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.governance_and_quality._quality_lineage.runner import _build_quality_lineage_payload
from examples.governance_and_quality._quality_lineage.runner import _run_quality_lineage_poc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_quality_lineage_payload',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _emit_summary(payload: Dict[str, object]) -> None:
    output = ConsoleOutput('di-effect.examples.quality_lineage')
    output.payload(payload, ('name', 'datasets', 'lineage_edges'))
    quality = payload['quality']
    output.kv('quality_builtin_ok', quality['builtin']['ok'])
    output.kv('quality_ge_available', quality['great_expectations']['available'])
    output.kv('quality_soda_available', quality['soda_core']['available'])
    output.kv('artifacts_dir', payload['artifacts_dir'])


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    return _run_quality_lineage_poc()


if __name__ == '__main__':
    _emit_summary(main())
