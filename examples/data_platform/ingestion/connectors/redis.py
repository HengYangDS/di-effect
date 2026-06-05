"""A-share positions snapshot (Redis) -> JSON file PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.ingestion._redis_snapshot.runner import _build_redis_snapshot_payload

# ============================================================================
# Main
# ============================================================================


def main() -> object:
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
