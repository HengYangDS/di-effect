"""A-share object store ingestion PoC with stubbed S3/OSS/FTP clients."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_ingestion._object_store.runner import build_object_store_payload

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return build_object_store_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_ingestion.storage.object_store',
        main(),
        keys=(
            'name',
            'rows_in',
            'rows_out',
            'sinks_written',
        ),
        blocks=('mermaid',),
    )
