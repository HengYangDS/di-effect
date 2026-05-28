"""Skill projection freshness opportunity checks.

Responsibility: surface stale local skill projections as existing-skill opportunities.
Usage: called by the skill opportunity report builder.
Boundary: compares derived local artifacts only; canonical proof truth stays in the proof ledger.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

import di_effect_tooling.repo.runtime.artifacts.skill_opportunities as skill_paths
from di_effect_tooling.repo.opportunity.skill_proof.report import build_skill_proof_report
from di_effect_tooling.repo.opportunity.skill_proof.report import render_skill_proof_markdown
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactProjection
from di_effect_tooling.repo.runtime.artifacts.sync import json_document_artifact_projection
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection

# ============================================================================
# Types and Constants
# ============================================================================

STALE_SKILL_PROOF_PROJECTION_ISSUE = 'stale_skill_proof_projection'

# ============================================================================
# Public API
# ============================================================================


def collect_skill_projection_freshness_opportunities(
    *,
    root: Path,
    skills_root: Path,
    severity: int,
    proof_report: Mapping[str, object] | None = None,
) -> list[dict[str, object]]:
    """Return existing-skill opportunities for stale local skill projections."""
    if not _any_existing_outputs(root):
        return []
    payload = (
        dict(proof_report)
        if proof_report is not None
        else build_skill_proof_report(root=root, skills_root=skills_root)
    )
    projections = _skill_proof_report_projections(root, payload=payload)
    stale_labels = _stale_projection_labels(projections)
    if not stale_labels:
        return []
    stale_list = ', '.join(stale_labels)
    return [
        {
            'id': 'di-effect-skill-portfolio-governance:stale_projection:skill-proof-report',
            'skill': 'di-effect-skill-portfolio-governance',
            'issue': STALE_SKILL_PROOF_PROJECTION_ISSUE,
            'severity': severity,
            'evidence': (
                'Existing local skill-proof projection is stale: '
                f'{stale_list}. Run `di-effect repo opportunity skill-proof` '
                'before using proof_report artifacts as skill truth.'
            ),
            'path': stale_list,
            'category': 'evidence_existing_skill',
        }
    ]


# ============================================================================
# Private Helpers
# ============================================================================


def _any_existing_outputs(root: Path) -> bool:
    return any(
        (root / path).is_file()
        for path in (
            skill_paths.SKILLS_PROOF_REPORT_JSON,
            skill_paths.SKILLS_PROOF_REPORT_MARKDOWN,
        )
    )


def _skill_proof_report_projections(
    root: Path,
    *,
    payload: dict[str, object],
) -> tuple[ArtifactProjection, ArtifactProjection]:
    markdown = render_skill_proof_markdown(payload)
    return (
        json_document_artifact_projection(
            root,
            skill_paths.SKILLS_PROOF_REPORT_JSON,
            payload,
            indent=2,
            sort_keys=True,
            label=skill_paths.SKILLS_PROOF_REPORT_JSON,
        ),
        text_artifact_projection(
            root,
            skill_paths.SKILLS_PROOF_REPORT_MARKDOWN,
            markdown,
            label=skill_paths.SKILLS_PROOF_REPORT_MARKDOWN,
        ),
    )


def _stale_projection_labels(projections: tuple[ArtifactProjection, ...]) -> list[str]:
    return [
        projection.label or projection.path.as_posix()
        for projection in projections
        if projection.path.is_file() and projection.is_mismatched()
    ]
