"""Governed transition contract query helpers.

Responsibility: aggregate normalized governed transition rows into stable token and flag views.
Usage: import from chronicle projection and transition tests that consume normalized rows.
Boundary: aggregation only; no contract construction, planning heuristics, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from .normalization import normalize_transition_contract_rows
from .normalization import normalize_transition_contract_tokens

# ============================================================================
# Public API
# ============================================================================


def transition_contract_value_tokens(rows: object, *, key: str) -> List[str]:
    """Return ordered unique tokens from one field across normalized transition rows."""
    values: List[str] = []
    seen = set()
    for row in normalize_transition_contract_rows(rows):
        raw = row.get(key)
        if isinstance(raw, (list, tuple, str)):
            tokens = normalize_transition_contract_tokens(raw)
        else:
            token = str(raw or '').strip()
            tokens = [token] if token else []
        for token in tokens:
            if token in seen:
                continue
            seen.add(token)
            values.append(token)
    return values


def transition_contract_any_compaction_required(rows: object) -> bool:
    """Return whether any normalized transition row requires compaction."""
    return any(
        bool(row.get('compaction_required')) for row in normalize_transition_contract_rows(rows)
    )
