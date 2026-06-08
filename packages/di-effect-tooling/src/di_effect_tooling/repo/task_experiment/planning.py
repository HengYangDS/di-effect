"""Experiment-lane retained plan helpers.

Responsibility: write the hypothesis, criteria, rubric, and candidate plan artifact for one lane.
Usage: import from experiment lane initialization CLI surfaces before candidate selection.
Boundary: retained plan artifact creation only; no Git branch or worktree mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from attrs import frozen

from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_output,
)
from di_effect_tooling.repo.task_branch.experiment.audit import experiment_audit_report_ref
from di_effect_tooling.repo.task_branch.experiment.plan import EXPERIMENT_LANE_PLAN_SCHEMA_VERSION
from di_effect_tooling.repo.task_branch.experiment.status import experiment_comparison_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import experiment_matrix_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import experiment_plan_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import (
    experiment_retrospective_markdown_ref,
)
from di_effect_tooling.repo.task_branch.experiment.status import experiment_retrospective_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import experiment_status_report_ref
from di_effect_tooling.repo.task_experiment.identity import normalize_candidate_names
from di_effect_tooling.repo.task_experiment.identity import require_experiment_slug
from di_effect_tooling.repo.task_experiment.identity import require_text
from di_effect_tooling.repo.task_experiment.identity import require_text_items
from di_effect_tooling.repo.task_experiment.matrix import matrix_candidate_rows
from di_effect_tooling.repo.task_experiment.matrix import parse_matrix_axes

# ============================================================================
# Types and Constants
# ============================================================================

_AGENT_LOOP_STEPS = (
    'state_hypothesis',
    'create_candidate_task_worktrees',
    'implement_candidate_pocs',
    'retain_candidate_evidence',
    'compare_candidates',
    'record_winner_decision',
    'dispose_losing_candidates',
    'audit_ready_for_absorption',
    'absorb_winner_through_closeout',
    'write_retrospective',
)


@frozen
class _ExperimentLaneInitializationResult:
    """Structured result for one experiment-lane plan initialization."""

    experiment_slug: str
    plan_path: Path
    payload: Mapping[str, object]


# ============================================================================
# Public API
# ============================================================================


def initialize_experiment_lane(
    primary_root: Path,
    *,
    experiment_slug: str,
    hypothesis: str,
    success_criteria: Sequence[str],
    evaluation_rubric: Sequence[str],
    candidate_names: Sequence[str] = (),
    single_candidate_justification: str = '',
    matrix_axes: Sequence[str] = (),
) -> _ExperimentLaneInitializationResult:
    """Write the retained plan artifact for one experiment lane."""
    slug = require_experiment_slug(experiment_slug)
    axes = parse_matrix_axes(matrix_axes) if matrix_axes else ()
    matrix_candidate_names = tuple(
        str(row.get('candidate') or '')
        for row in (matrix_candidate_rows(axes, experiment_slug=slug) if axes else ())
    )
    normalized_candidates = normalize_candidate_names(candidate_names) or matrix_candidate_names
    payload = _experiment_plan_payload(
        experiment_slug=slug,
        hypothesis=require_text(hypothesis, field='hypothesis'),
        success_criteria=require_text_items(success_criteria, field='success criteria'),
        evaluation_rubric=require_text_items(evaluation_rubric, field='evaluation rubric'),
        candidate_names=normalized_candidates,
        single_candidate_justification=str(single_candidate_justification or '').strip(),
        matrix_axes=axes,
    )
    plan_path = write_json_document_output(
        primary_root,
        experiment_plan_report_ref(slug),
        payload,
        indent=2,
        ensure_ascii=True,
        sort_keys=True,
        encoding='utf-8',
    )
    return _ExperimentLaneInitializationResult(
        experiment_slug=slug,
        plan_path=plan_path,
        payload=payload,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _experiment_plan_payload(
    *,
    experiment_slug: str,
    hypothesis: str,
    success_criteria: tuple[str, ...],
    evaluation_rubric: tuple[str, ...],
    candidate_names: tuple[str, ...],
    single_candidate_justification: str,
    matrix_axes: tuple[Mapping[str, object], ...],
) -> Mapping[str, object]:
    return {
        'schema_version': EXPERIMENT_LANE_PLAN_SCHEMA_VERSION,
        'generated_at': utc_now(),
        'experiment_slug': experiment_slug,
        'hypothesis': hypothesis,
        'success_criteria': success_criteria,
        'evaluation_rubric': evaluation_rubric,
        'candidate_names': candidate_names,
        'single_candidate_justification': single_candidate_justification,
        'matrix_axes': matrix_axes,
        'artifact_refs': {
            'plan_json': experiment_plan_report_ref(experiment_slug),
            'status_json': experiment_status_report_ref(experiment_slug),
            'comparison_json': experiment_comparison_report_ref(experiment_slug),
            'audit_json': experiment_audit_report_ref(experiment_slug),
            'matrix_json': experiment_matrix_report_ref(experiment_slug),
            'retrospective_json': experiment_retrospective_report_ref(experiment_slug),
            'retrospective_markdown': experiment_retrospective_markdown_ref(experiment_slug),
        },
        'agent_loop': {
            'steps': _AGENT_LOOP_STEPS,
            'chat_only_decision_allowed': False,
            'candidate_branches_local_only': True,
            'winner_absorption_uses_task_closeout': True,
            'remote_review_branch_role': 'submit/*',
        },
        'policy': {
            'plan_required_before_candidate_selection': True,
            'retained_evidence_required': True,
            'losing_candidate_disposition_required': True,
        },
    }
