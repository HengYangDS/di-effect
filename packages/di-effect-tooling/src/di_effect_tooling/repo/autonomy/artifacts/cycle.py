"""Autonomy cycle artifact constants.

Responsibility: declare canonical single-agent cycle artifact paths.
Usage: import constants from autonomy cycle commands and chronicle resolution.
Boundary: constants only; no path creation or filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.autonomy.artifacts.base import AUTONOMY_ARTIFACTS_ROOT

# ============================================================================
# Types and Constants
# ============================================================================

AUTONOMY_LATEST_CYCLE_JSON = AUTONOMY_ARTIFACTS_ROOT + '/latest_cycle.json'
AUTONOMY_EVENTS_JSONL = AUTONOMY_ARTIFACTS_ROOT + '/events.jsonl'
