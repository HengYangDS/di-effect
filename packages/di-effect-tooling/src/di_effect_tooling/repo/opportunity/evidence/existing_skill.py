"""Existing-skill residual evidence shape mapping.

Responsibility: map evidence issue keys to the skill authority and report shape that handles them.
Usage: called by skill opportunity evidence mining before rendering existing-skill rows.
Boundary: static taxonomy only; no scanning, filesystem access, or proof behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.opportunity.evidence.remote_ci import CI_RUNTIME_PARITY_SKILL
from di_effect_tooling.repo.opportunity.evidence.textual.residuals import (
    GITLAB_PROJECT_SURFACE_RESIDUAL_ISSUE,
)
from di_effect_tooling.repo.opportunity.evidence.textual.residuals import (
    QUALITY_GATE_OUTPUT_AGGREGATION_RESIDUAL_ISSUE,
)

# ============================================================================
# Types and Constants
# ============================================================================

ExistingSkillEvidenceShape = tuple[str, str, int, str]

QUALITY_GATE_TRIAGE_OWNER = 'di-effect-quality-gate-triage'
REPO_INFRASTRUCTURE_OWNER = 'di-effect-repo-infrastructure-governance'
CI_RUNTIME_RESIDUAL_ISSUE = 'ci_runtime_residual_evidence'
QUALITY_GATE_TIMING_RESIDUAL_ISSUE = 'quality_gate_timing_residual_evidence'

_EXISTING_SKILL_EVIDENCE_SHAPES = {
    CI_RUNTIME_RESIDUAL_ISSUE: (
        CI_RUNTIME_PARITY_SKILL,
        CI_RUNTIME_RESIDUAL_ISSUE,
        40,
        'ci-runtime-parity residual',
    ),
    QUALITY_GATE_TIMING_RESIDUAL_ISSUE: (
        QUALITY_GATE_TRIAGE_OWNER,
        QUALITY_GATE_TIMING_RESIDUAL_ISSUE,
        40,
        'quality-gate timing residual',
    ),
    QUALITY_GATE_OUTPUT_AGGREGATION_RESIDUAL_ISSUE: (
        QUALITY_GATE_TRIAGE_OWNER,
        QUALITY_GATE_OUTPUT_AGGREGATION_RESIDUAL_ISSUE,
        35,
        'quality-gate output aggregation residual',
    ),
    GITLAB_PROJECT_SURFACE_RESIDUAL_ISSUE: (
        REPO_INFRASTRUCTURE_OWNER,
        GITLAB_PROJECT_SURFACE_RESIDUAL_ISSUE,
        35,
        'GitLab project-surface residual',
    ),
}

# ============================================================================
# Public API
# ============================================================================


def existing_skill_evidence_shape(issue_key: str) -> ExistingSkillEvidenceShape:
    """Return the report shape for an existing-skill residual issue key."""
    return _EXISTING_SKILL_EVIDENCE_SHAPES.get(
        issue_key,
        (issue_key, 'existing_skill_residual_evidence', 40, 'existing-skill residual'),
    )
