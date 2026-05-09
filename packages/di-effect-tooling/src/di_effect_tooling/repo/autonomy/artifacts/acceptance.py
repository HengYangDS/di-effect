"""Autonomy acceptance artifact constants.

Responsibility: declare canonical problem-triggered acceptance artifact paths.
Usage: import from problem-triggered acceptance workflow modules.
Boundary: constants only; no path creation or filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.autonomy.artifacts.base import AUTONOMY_ARTIFACTS_ROOT

# ============================================================================
# Types and Constants
# ============================================================================

AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_DIR = (
    AUTONOMY_ARTIFACTS_ROOT + '/problem_triggered_acceptance'
)
AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_LATEST_JSON = (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_DIR + '/latest.json'
)
AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_ARCHIVE_DIR = (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_DIR + '/archive'
)
AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_INDEX_JSONL = (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_DIR + '/index.jsonl'
)
