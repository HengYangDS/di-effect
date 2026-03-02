"""A-share object store ingestion PoC with stubbed S3/OSS/FTP clients."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.data_ingestion._object_store.pipeline import build_object_store_poc
from examples.data_ingestion._object_store.runner import build_object_store_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_object_store_payload',
    'build_object_store_poc',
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
    output = ConsoleOutput('di-effect.examples.data_ingestion.object_store')
    output.payload(
        payload,
        (
            'name',
            'rows_in',
            'rows_out',
            'sinks_written',
        ),
    )
    output.block(payload['mermaid'])


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return build_object_store_payload()


if __name__ == '__main__':
    _emit_summary(main())
