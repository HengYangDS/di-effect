"""Data-platform memmap storage example.

Responsibility:
    Build an A-share factor payload for memmap-shaped storage.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.ingestion.storage.memmap``.
Boundary:
    Local payload proof only; optional numerical dependencies may skip execution deterministically.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.ingestion._memmap_storage.runner import _build_memmap_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_memmap_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_platform.ingestion.storage.memmap', main(), payload_label='payload'
    )
