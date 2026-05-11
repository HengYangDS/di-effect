"""Autonomy Temporal artifact constants.

Responsibility: declare canonical Temporal autonomy runtime report paths.
Usage: import constants from autonomy runtime checks and tests.
Boundary: constants only; no path creation or filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.autonomy.artifacts.base import AUTONOMY_ARTIFACTS_ROOT

# ============================================================================
# Types and Constants
# ============================================================================

AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON = AUTONOMY_ARTIFACTS_ROOT + '/temporal_runtime_report.json'
AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL = AUTONOMY_ARTIFACTS_ROOT + '/temporal_runtime_facts.jsonl'
AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON = (
    AUTONOMY_ARTIFACTS_ROOT + '/temporal_schedules_report.json'
)
AUTONOMY_TEMPORAL_CYCLE_REPORT_JSON = AUTONOMY_ARTIFACTS_ROOT + '/temporal_cycle_report.json'
AUTONOMY_TEMPORAL_WORKER_REPORT_JSON = AUTONOMY_ARTIFACTS_ROOT + '/temporal_worker_report.json'
