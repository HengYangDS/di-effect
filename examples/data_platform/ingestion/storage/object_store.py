"""Data-platform object-store ingestion example.

Responsibility:
    Build an A-share object-store ingestion payload with S3, OSS, and FTP shaped sinks.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.ingestion.storage.object_store``.
Boundary:
    Object-store payload construction only; external clients stay stubbed.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.ingestion._object_store.runner import build_object_store_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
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
