"""A-share object-store ingestion example with stubbed S3/OSS/FTP clients."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.ingestion._object_store.runner import build_object_store_payload

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return build_object_store_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_platform.ingestion.storage.object_store',
        main(),
        keys=(
            'name',
            'rows_in',
            'rows_out',
            'sinks_written',
        ),
        blocks=('mermaid',),
    )
