"""Refactor-opportunity artifact path defaults.

Responsibility: provide canonical artifact paths for refactor opportunity discovery flows.
Usage: import constants instead of hard-coded refactor opportunity artifact strings.
Boundary: pure constants only; no filesystem, process, or network access.
"""

# ============================================================================
# Types and Constants
# ============================================================================

REFACTOR_ARTIFACTS_ROOT = 'var/artifacts/refactor'
REFACTOR_OPPORTUNITIES_JSON = REFACTOR_ARTIFACTS_ROOT + '/opportunities.json'
REFACTOR_OPPORTUNITIES_MARKDOWN = REFACTOR_ARTIFACTS_ROOT + '/opportunities.md'
REFACTOR_RECOMMENDATIONS_JSON = REFACTOR_ARTIFACTS_ROOT + '/recommendations.json'
REFACTOR_DESTRUCTIVE_LANE_JSON = REFACTOR_ARTIFACTS_ROOT + '/destructive_lane.json'
REFACTOR_GRAPH_INDEX_JSON = REFACTOR_ARTIFACTS_ROOT + '/graph_index.json'
REFACTOR_OPPORTUNITY_TASKS_JSON = REFACTOR_ARTIFACTS_ROOT + '/opportunity_tasks.json'
REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON = REFACTOR_ARTIFACTS_ROOT + '/opportunity_sync_policy.json'
REFACTOR_OPPORTUNITY_WEIGHTS_JSON = REFACTOR_ARTIFACTS_ROOT + '/opportunity_weights.json'
