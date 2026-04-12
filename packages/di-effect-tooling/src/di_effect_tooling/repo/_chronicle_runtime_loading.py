"""Chronicle runtime loading helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_contracts.repo.chronicle_rows import chronicle_entry_kind
from di_effect_contracts.repo.chronicle_rows import chronicle_is_event
<<<<<<< HEAD
from di_effect_stdlib.config.loaders.files import load_optional_jsonl_mappings

# ============================================================================
# Public API
# ============================================================================


def load_chronicle_rows(path: Path) -> List[Dict[str, object]]:
    """Load raw Chronicle-compatible JSONL rows from disk."""
    return load_optional_jsonl_mappings(path, skip_invalid=True)


def load_kernel_chronicle_rows(path: Path) -> List[Dict[str, object]]:
    """Load Chronicle rows filtered to the canonical kernel event envelope."""
    return [row for row in load_chronicle_rows(path) if chronicle_is_event(row)]


def load_transition_chronicle_rows(path: Path) -> List[Dict[str, object]]:
    """Load Chronicle rows filtered to transition entries."""
    return [row for row in load_kernel_chronicle_rows(path) if chronicle_entry_kind(row) == 'transition']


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
        if chronicle_entry_kind(row) == entry_kind_token and _chronicle_runtime_matches(row, runtime_token)
||||||| cdf0a5b61
=======

from di_effect_stdlib.config.loaders.files import load_optional_jsonl_mappings

# ============================================================================
# Public API
# ============================================================================


def load_chronicle_rows(path: Path) -> List[Dict[str, object]]:
    """Load raw Chronicle-compatible JSONL rows from disk."""
    return load_optional_jsonl_mappings(path, skip_invalid=True)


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
        and _chronicle_runtime_matches(row, runtime_token)
>>>>>>> dev
    ]
    if max_rows is None or int(max_rows) <= 0 or len(rows) <= int(max_rows):
        return rows
    return rows[-int(max_rows) :]


# ============================================================================
# Private Helpers
# ============================================================================


def _chronicle_runtime_matches(row: Dict[str, object], runtime: str) -> bool:
    """Return whether one chronicle row belongs to the requested runtime."""
    runtime_token = str(runtime or '').strip()
    if not runtime_token:
        return False
    top_level_runtime = str(row.get('runtime') or '').strip()
    if top_level_runtime == runtime_token:
        return True
    payload = row.get('payload')
    if not isinstance(payload, dict):
        return False
    return str(payload.get('runtime') or '').strip() == runtime_token
