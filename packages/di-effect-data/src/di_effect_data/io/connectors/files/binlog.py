"""Binlog JSONL connector helpers.

Responsibility: Read binlog JSONL sources and normalize to CDC events.
Usage: Use when metadata describes binlog JSONL sources.
Boundary: No ingest orchestration or storage management.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping

from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.cdc.binlog import BINLOG_SEQ_MULTIPLIER
from di_effect_data.cdc.binlog import binlog_events_to_cdc
from di_effect_data.cdc.binlog import read_binlog_jsonl
from di_effect_data.io.connectors.access import require_path
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.semantics import SOURCE_FORMAT_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PATH_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PK_KEY

# ============================================================================
# Public API
# ============================================================================


def read_binlog_source(metadata: Mapping[str, object]) -> List[Dict[str, object]]:
    """Read binlog JSONL rows and normalize to CDC events."""
    path = Path(require_path(metadata, SOURCE_PATH_KEY))
    fmt = normalize_non_empty_str(
        metadata.get(SOURCE_FORMAT_KEY),
        field=SOURCE_FORMAT_KEY,
        lower=True,
    )
    if fmt not in ('jsonl', 'binlog-jsonl'):
        raise ValueError('binlog source requires source.format=jsonl or binlog-jsonl')
    params = resolve_params(metadata, SOURCE_PARAMS_KEY)
    pk_spec = metadata.get(SOURCE_PK_KEY) or params.get('pk')
    encoding = str(params.get('encoding') or 'utf-8')
    ingest_lag_s = normalize_int(params.get('binlog.ingest_lag_s'), default=1)
    seq_multiplier = normalize_int(
        params.get('binlog.seq_multiplier'),
        default=BINLOG_SEQ_MULTIPLIER,
    )
    events = read_binlog_jsonl(path, encoding=encoding)
    return binlog_events_to_cdc(
        events,
        pk_spec=pk_spec,
        ingest_lag_s=ingest_lag_s,
        seq_multiplier=seq_multiplier,
    )
