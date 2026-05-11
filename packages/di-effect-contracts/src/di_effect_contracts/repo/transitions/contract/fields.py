"""Governed transition contract field groups.

Responsibility: define stable field-group constants for governed transition contract rows.
Usage: import from transition normalization and query surfaces that need canonical field names.
Boundary: constants only; no normalization, aggregation, or contract construction behavior.
"""

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_REUSE_DECISIONS = (
    'reuse',
    'extend',
    'extract',
    'new',
)
TRANSITION_VERBS = (
    'resolve',
    'construct',
    'change',
    'prove',
    'derive',
    'verify',
    'archive',
    'evolve',
)
TRANSITION_CONTRACT_TEXT_FIELDS = (
    'id',
    'stage',
    'reuse_decision',
    'reuse_decision_source',
)
TRANSITION_CONTRACT_BOOL_FIELDS = ('compaction_required',)
TRANSITION_CONTRACT_LIST_FIELDS = (
    'subject_ids',
    'contract_ids',
    'owner_surfaces',
    'principle_ids',
    'proof_set_ids',
    'projection_ids',
    'construction_set_ids',
    'verbs',
    'inscription_refs',
)
TRANSITION_CONTRACT_FIELDS = (
    *TRANSITION_CONTRACT_TEXT_FIELDS,
    *TRANSITION_CONTRACT_BOOL_FIELDS,
    *TRANSITION_CONTRACT_LIST_FIELDS,
)
