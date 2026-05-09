"""Emit DataHub catalog payloads (A-share sample)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.governance_and_quality._datahub_integration.runner import _run_datahub_emit_poc

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return _run_datahub_emit_poc()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.datahub_integration',
        main(),
        keys=(
            'entries',
            'emit_requested',
            'datahub_available',
            'emitted_count',
            'emit_error',
            'artifacts_dir',
        ),
    )
