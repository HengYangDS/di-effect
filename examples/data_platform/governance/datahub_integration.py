"""Data-platform DataHub payload example.

Responsibility:
    Build DataHub-compatible catalog payloads for data-platform governance.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.governance.datahub_integration``.
Boundary:
    Catalog payload construction only; DataHub emission remains a local availability boundary.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.governance._datahub_integration.runner import (
    _build_datahub_catalog_payload_reference,
)

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_datahub_catalog_payload_reference()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.datahub_integration',
        main(),
        keys=(
            'entries',
            'datahub_available',
            'payloads_written',
            'portal_emit_supported',
            'artifacts_dir',
        ),
    )
