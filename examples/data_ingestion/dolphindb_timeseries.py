"""DolphinDB table -> memmap directory ETL PoC for low-code pipelines."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.data_ingestion._dolphindb_timeseries.pipeline import build_dolphindb_memmap_poc
from examples.data_ingestion._dolphindb_timeseries.runner import _build_dolphindb_memmap_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_dolphindb_memmap_payload',
    'build_dolphindb_memmap_poc',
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
    output = ConsoleOutput('di-effect.examples.data_ingestion.dolphindb_timeseries')
    if payload.get('skipped'):
        output.kv('payload', payload)
        return
    output.payload(
        payload,
        (
            'name',
            'steps',
            'rows_in',
            'rows_out',
            'layout',
            'files',
            'output_sum',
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
    return _build_dolphindb_memmap_payload()


if __name__ == '__main__':
    _emit_summary(main())
