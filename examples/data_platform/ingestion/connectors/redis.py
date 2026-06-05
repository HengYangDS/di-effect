"""Data-platform Redis snapshot example.

Responsibility:
    Build an A-share positions snapshot payload from Redis-shaped input to JSON output.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.ingestion.connectors.redis``.
Boundary:
    Snapshot payload construction only; Redis and JSON persistence stay local doubles.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.ingestion._redis_snapshot.runner import _build_redis_snapshot_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_redis_snapshot_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_platform.ingestion.connectors.redis',
        main(),
        keys=(
            'name',
            'steps',
            'edges',
            'rows_out',
            'snapshot_keys',
            'sink_written',
        ),
        blocks=('mermaid',),
    )
