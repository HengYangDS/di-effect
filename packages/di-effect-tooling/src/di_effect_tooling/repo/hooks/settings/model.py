"""Hook settings data model.

Responsibility: define the canonical hook environment key and resolved settings container.
Usage: imported by hook settings readers and callers that need the env key.
Boundary: data model only; parsing and semantic accessors live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

HOOKS_ENV = 'DI_EFFECT_HOOKS'

# ============================================================================
# Public API
# ============================================================================


@frozen
class HookSettings:
    """Resolved hook operator settings."""

    values: dict[str, str]
    runtime: str
    pre_commit_proof: str
    pre_push_mode: str
    pre_push_proof: str
    pre_push_branch_bypassed: bool
    pre_push_skip_requested: bool
