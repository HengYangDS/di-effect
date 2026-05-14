"""Chronicle loading helpers.

Responsibility: load chronicle JSONL rows and derive kernel/runtime filtered views.
Usage: import from reporting, workflow, and chronicle resolution helpers.
Boundary: filesystem reads only; no normalization or projection behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import cast

from di_effect_contracts.repo.chronicle.rows import chronicle_entry_kind
from di_effect_contracts.repo.chronicle.rows import chronicle_is_event
from di_effect_stdlib.config.loaders.formats.jsonl.load import load_optional_jsonl_mappings
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

CHRONICLE_LOAD_REF_PREVIEW_LIMIT = 100

# ============================================================================
# Public API
# ============================================================================


def load_chronicle_rows(path: Path) -> List[Dict[str, object]]:
    """Load raw Chronicle-compatible JSONL rows from disk."""
    return [
        compact_chronicle_row(row) for row in load_optional_jsonl_mappings(path, skip_invalid=True)
    ]


def compact_chronicle_row(row: Dict[str, object]) -> Dict[str, object]:
    """Return one context-bounded Chronicle row projection."""
    compacted = dict(row)
    _compact_ref_field(
        compacted,
        field='inscription_refs',
        count_field='inscription_ref_count',
        truncated_field='inscription_refs_truncated',
    )
    _compact_ref_field(
        compacted,
        field='paths',
        count_field='path_ref_count',
        truncated_field='paths_truncated',
    )
    return compacted


def load_kernel_chronicle_rows(path: Path) -> List[Dict[str, object]]:
    """Load Chronicle rows filtered to the canonical kernel event envelope."""
    return [row for row in load_chronicle_rows(path) if chronicle_is_event(row)]


def load_transition_chronicle_rows(path: Path) -> List[Dict[str, object]]:
    """Load Chronicle rows filtered to transition entries."""
    return [
        row for row in load_kernel_chronicle_rows(path) if chronicle_entry_kind(row) == 'transition'
    ]


def load_runtime_chronicle_rows(
    path: Path,
    *,
    runtime: str,
    entry_kind: str = 'run',
    max_rows: Optional[int] = None,
) -> List[Dict[str, object]]:
    """Load chronicle rows filtered to one runtime execution stream."""
    runtime_token = str(runtime or '').strip()
    entry_kind_token = str(entry_kind or '').strip()
    rows = [
        row
        for row in load_kernel_chronicle_rows(path)
        if chronicle_entry_kind(row) == entry_kind_token
        and _chronicle_row_matches_runtime(row, runtime_token)
    ]
    if max_rows is None or int(max_rows) <= 0 or len(rows) <= int(max_rows):
        return rows
    return rows[-int(max_rows) :]


# ============================================================================
# Private Helpers
# ============================================================================


def _chronicle_row_matches_runtime(row: Dict[str, object], runtime: str) -> bool:
    runtime_token = str(runtime or '').strip()
    if not runtime_token:
        return False
    top_level_runtime = str(row.get('runtime') or '').strip()
    if top_level_runtime == runtime_token:
        return True
    payload = mapping_or_empty(row.get('payload'))
    return str(payload.get('runtime') or '').strip() == runtime_token


def _compact_ref_field(
    row: Dict[str, object],
    *,
    field: str,
    count_field: str,
    truncated_field: str,
) -> None:
    values = row.get(field)
    if not isinstance(values, list):
        return
    tokens = [str(item).strip() for item in values if isinstance(item, str) and str(item).strip()]
    if len(tokens) <= CHRONICLE_LOAD_REF_PREVIEW_LIMIT:
        return
    row[field] = tokens[:CHRONICLE_LOAD_REF_PREVIEW_LIMIT]
    row[count_field] = len(tokens)
    row[truncated_field] = True
    row[f'{field}_preview_limit'] = CHRONICLE_LOAD_REF_PREVIEW_LIMIT


def _string_object_dict(value: object) -> Dict[str, object]:
    """Return one string-key dict view for Chronicle payload access."""
    if isinstance(value, dict):
        return cast(Dict[str, object], value)
    return {}
