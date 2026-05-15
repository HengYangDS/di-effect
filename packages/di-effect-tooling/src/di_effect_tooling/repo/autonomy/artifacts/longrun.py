"""Autonomy long-run artifact constants.

Responsibility: declare canonical long-run checkpoint artifact paths.
Usage: import constants from autonomy long-run commands and tests.
Boundary: constants only; no path creation or filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.autonomy.artifacts.base import AUTONOMY_ARTIFACTS_ROOT

# ============================================================================
# Types and Constants
# ============================================================================

AUTONOMY_LONGRUN_DIR = AUTONOMY_ARTIFACTS_ROOT + '/longrun'
AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON = AUTONOMY_LONGRUN_DIR + '/latest_checkpoint.json'
AUTONOMY_LONGRUN_EVENTS_JSONL = AUTONOMY_LONGRUN_DIR + '/events.jsonl'
