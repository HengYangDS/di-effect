"""Transition runtime field constants.

Responsibility: define canonical transition runtime modes and statuses.
Usage: import from transition runtime contract modules and tests that need stable mode/status
tokens.
Boundary: constants only; no normalization or contract construction.
"""

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_RUN_MODES = (
    'observe',
    'advise',
    'block',
    'auto',
)
TRANSITION_RUNTIME_STATUSES = (
    'planned',
    'running',
    'succeeded',
    'failed',
    'blocked',
    'cancelled',
)
DEFAULT_PLAN_MODE = 'observe'
DEFAULT_PLAN_STATUS = 'planned'
DEFAULT_RUN_STATUS = 'running'
DEFAULT_EVIDENCE_STATUS = 'succeeded'
DEFAULT_OUTCOME_STATUS = 'succeeded'
