"""Shared utilities for data platform examples."""

from ._health_snapshot_utils import apply_health_template
from ._io_utils import require
from ._io_utils import resolve_db_path
from ._io_utils import write_csv
from ._io_utils import write_json
from ._io_utils import write_jsonl
from ._run_context_utils import as_of_ts_from_context
from ._run_context_utils import build_run_context

__all__ = [
    'apply_health_template',
    'as_of_ts_from_context',
    'build_run_context',
    'require',
    'resolve_db_path',
    'write_csv',
    'write_json',
    'write_jsonl',
]
