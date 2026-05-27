"""Skill-opportunity artifact path defaults.

Responsibility: provide canonical artifact paths for skill opportunity discovery and tuning flows.
Usage: import constants instead of hard-coded skill opportunity artifact strings.
Boundary: pure constants only; no filesystem, process, or network access.
"""

# ============================================================================
# Types and Constants
# ============================================================================

SKILLS_ARTIFACTS_ROOT = 'var/artifacts/skills'
SKILLS_OPPORTUNITIES_JSON = SKILLS_ARTIFACTS_ROOT + '/opportunities.json'
SKILLS_OPPORTUNITIES_MARKDOWN = SKILLS_ARTIFACTS_ROOT + '/opportunities.md'
SKILLS_PROOF_REPORT_JSON = SKILLS_ARTIFACTS_ROOT + '/proof_report.json'
SKILLS_PROOF_REPORT_MARKDOWN = SKILLS_ARTIFACTS_ROOT + '/proof_report.md'
SKILLS_PROOF_TASKS_JSON = SKILLS_ARTIFACTS_ROOT + '/proof_tasks.json'
SKILLS_OPPORTUNITY_TUNE_REPORT_JSON = (
    SKILLS_ARTIFACTS_ROOT + '/opportunity_learning_tune_report.json'
)
SKILLS_OPPORTUNITY_TASKS_JSON = SKILLS_ARTIFACTS_ROOT + '/opportunity_tasks.json'
SKILLS_OPPORTUNITY_SYNC_POLICY_JSON = SKILLS_ARTIFACTS_ROOT + '/opportunity_sync_policy.json'
SKILLS_OPPORTUNITY_WEIGHTS_JSON = SKILLS_ARTIFACTS_ROOT + '/opportunity_weights.json'
SKILLS_HISTORY_DIR = SKILLS_ARTIFACTS_ROOT + '/history'
SKILLS_HISTORY_MAX_SNAPSHOTS = 20
SKILLS_HISTORY_OPPORTUNITIES_GLOB = SKILLS_HISTORY_DIR + '/opportunities_*.json'
SKILLS_HISTORY_OPPORTUNITY_TASKS_GLOB = SKILLS_HISTORY_DIR + '/opportunity_tasks_*.json'
