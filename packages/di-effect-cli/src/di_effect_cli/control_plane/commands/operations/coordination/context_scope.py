"""Coordination context-scope helpers.

Responsibility: derive non-task subject and context-ref scopes from coordination actions.
Usage: imported by coordination claim commands and scope preview helpers.
Boundary: pure context extraction only; task scope and presentation stay in ``scope.py``.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_core.normalize.tokens.sequences.lists import list_tokens

# ============================================================================
# Public API
# ============================================================================


def coordination_scope_subject_ids(actions: List[Dict[str, object]]) -> List[str]:
    """Return unique subject ids referenced by coordination actions."""
    subject_ids: List[str] = []
    for action in actions:
        for subject_id in list_tokens(action.get('subject_ids')):
            if subject_id not in subject_ids:
                subject_ids.append(subject_id)
    return subject_ids


def coordination_scope_refs(actions: List[Dict[str, object]]) -> List[str]:
    """Return unique context refs referenced by coordination actions."""
    refs: List[str] = []
    for action in actions:
        for ref in list_tokens(action.get('context_refs')):
            if ref not in refs:
                refs.append(ref)
    return refs
