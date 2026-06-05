"""Data-platform multi-sink fanout example.

Responsibility:
    Build an A-share fanout payload that writes one transformed dataset to multiple sinks.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.fusion.multi_sink``.
Boundary:
    Multi-sink graph payload only; external sink writes stay simulated.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.fusion._multi_sink.runner import _build_multi_sink_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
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
