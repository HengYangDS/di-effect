"""A-share factor memmap ETL PoC for low-code pipelines."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.data_ingestion._memmap_storage.pipeline import build_memmap_poc
from examples.data_ingestion._memmap_storage.runner import _build_memmap_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_memmap_payload',
    'build_memmap_poc',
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
    output = ConsoleOutput('di-effect.examples.data_ingestion.memmap_storage')
    output.kv('payload', payload)


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return _build_memmap_payload()


if __name__ == '__main__':
    _emit_summary(main())
