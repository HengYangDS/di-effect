"""A-share positions snapshot (Redis) -> JSON file PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.data_ingestion._redis_snapshot.pipeline import build_redis_snapshot_poc
from examples.data_ingestion._redis_snapshot.runner import _build_redis_snapshot_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_redis_snapshot_payload',
    'build_redis_snapshot_poc',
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
    output = ConsoleOutput('di-effect.examples.data_ingestion.redis_snapshot')
    output.payload(
        payload,
        (
            'name',
            'steps',
            'edges',
            'rows_out',
            'snapshot_keys',
            'sink_written',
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
    return _build_redis_snapshot_payload()


if __name__ == '__main__':
    _emit_summary(main())
