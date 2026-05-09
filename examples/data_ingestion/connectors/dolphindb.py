"""DolphinDB table -> memmap directory ETL PoC for low-code pipelines."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_ingestion._dolphindb_timeseries.runner import _build_dolphindb_memmap_payload

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return _build_dolphindb_memmap_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    _payload = main()
    _skipped = bool(_payload.get('skipped'))
    emit_payload_summary(
        'di-effect.examples.data_ingestion.connectors.dolphindb',
        _payload,
        keys=()
        if _skipped
        else (
            'name',
            'steps',
            'rows_in',
            'rows_out',
            'layout',
            'files',
            'output_sum',
        ),
        blocks=() if _skipped else ('mermaid',),
        payload_label='payload' if _skipped else None,
    )
