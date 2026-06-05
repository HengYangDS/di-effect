"""A-share multi-sink fanout example for the data-platform DSL."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.fusion._multi_sink.runner import _build_multi_sink_payload

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return _build_multi_sink_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.multi_sink',
        main(),
        keys=(
            'name',
            'steps',
            'edges',
            'rows_in',
            'rows_out',
            'sinks_written',
        ),
        blocks=('mermaid',),
    )
