"""A-share factor memmap ETL PoC for low-code pipelines."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.ingestion._memmap_storage.runner import _build_memmap_payload

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return _build_memmap_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_platform.ingestion.storage.memmap', main(), payload_label='payload'
    )
