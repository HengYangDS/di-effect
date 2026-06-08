"""Experiment-lane retrospective artifact helpers.

Responsibility: write retained JSON and Markdown closure summaries for one experiment lane.
Usage: import from experiment retrospective CLI surfaces after comparison and audit evidence exist.
Boundary: retrospective artifact creation only; no Git branch or worktree mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from attrs import frozen

from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_output,
)
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_output
from di_effect_tooling.repo.task_branch.experiment.audit import build_experiment_lane_audit
from di_effect_tooling.repo.task_branch.experiment.audit import experiment_audit_report_ref
from di_effect_tooling.repo.task_branch.experiment.comparison import (
    build_experiment_lane_comparison,
)
from di_effect_tooling.repo.task_branch.experiment.status import experiment_comparison_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import experiment_plan_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import (
    experiment_retrospective_markdown_ref,
)
from di_effect_tooling.repo.task_branch.experiment.status import experiment_retrospective_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import experiment_status_report_ref
from di_effect_tooling.repo.task_experiment.identity import normalize_candidate_name
from di_effect_tooling.repo.task_experiment.identity import require_experiment_slug
from di_effect_tooling.repo.task_experiment.identity import require_text
from di_effect_tooling.repo.task_experiment.identity import text_tuple

# ============================================================================
# Types and Constants
# ============================================================================

EXPERIMENT_RETROSPECTIVE_SCHEMA_VERSION = 'di-effect.experiment-lane-retrospective.v1'


@frozen
class _ExperimentRetrospectiveResult:
    """Structured result for one experiment retrospective artifact write."""

    experiment_slug: str
    retrospective_json_path: Path
    retrospective_markdown_path: Path
    payload: Mapping[str, object]


# ============================================================================
# Public API
# ============================================================================


def write_experiment_retrospective(
    primary_root: Path,
    *,
    experiment_slug: str,
    winner_candidate: str,
    decision_summary: str,
    lessons: Sequence[str] = (),
    next_steps: Sequence[str] = (),
) -> _ExperimentRetrospectiveResult:
    """Write retained retrospective JSON and Markdown artifacts for one experiment lane."""
    slug = require_experiment_slug(experiment_slug)
    winner = normalize_candidate_name(winner_candidate)
    payload = _retrospective_payload(
        primary_root,
        experiment_slug=slug,
        winner_candidate=winner,
        decision_summary=require_text(decision_summary, field='decision summary'),
        lessons=text_tuple(lessons),
        next_steps=text_tuple(next_steps),
    )
    retrospective_json_path = write_json_document_output(
        primary_root,
        experiment_retrospective_report_ref(slug),
        payload,
        indent=2,
        ensure_ascii=True,
        sort_keys=True,
        encoding='utf-8',
    )
    retrospective_markdown_path = write_text_output(
        primary_root,
        experiment_retrospective_markdown_ref(slug),
        _render_retrospective_markdown(payload),
        encoding='utf-8',
        newline='\n',
    )
    return _ExperimentRetrospectiveResult(
        experiment_slug=slug,
        retrospective_json_path=retrospective_json_path,
        retrospective_markdown_path=retrospective_markdown_path,
        payload=payload,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _retrospective_payload(
    primary_root: Path,
    *,
    experiment_slug: str,
    winner_candidate: str,
    decision_summary: str,
    lessons: tuple[str, ...],
    next_steps: tuple[str, ...],
) -> Mapping[str, object]:
    comparison = build_experiment_lane_comparison(
        primary_root,
        experiment_slug=experiment_slug,
        winner_candidate=winner_candidate,
        max_candidates=-1,
        max_evidence_refs_per_candidate=-1,
    )
    audit = build_experiment_lane_audit(
        primary_root,
        experiment_slug=experiment_slug,
        winner_candidate=winner_candidate,
        max_candidates=-1,
    )
    return {
        'schema_version': EXPERIMENT_RETROSPECTIVE_SCHEMA_VERSION,
        'generated_at': utc_now(),
        'experiment_slug': experiment_slug,
        'winner_candidate': winner_candidate,
        'decision_summary': decision_summary,
        'lessons': lessons,
        'next_steps': next_steps,
        'artifact_refs': {
            'plan_json': experiment_plan_report_ref(experiment_slug),
            'status_json': experiment_status_report_ref(experiment_slug),
            'comparison_json': experiment_comparison_report_ref(experiment_slug),
            'audit_json': experiment_audit_report_ref(experiment_slug),
            'retrospective_json': experiment_retrospective_report_ref(experiment_slug),
            'retrospective_markdown': experiment_retrospective_markdown_ref(experiment_slug),
        },
        'comparison': {
            'overall_status': comparison.get('overall_status') or 'unknown',
            'summary': comparison.get('summary') or {},
            'gates': comparison.get('gates') or {},
        },
        'audit': {
            'overall_status': audit.get('overall_status') or 'unknown',
            'summary': audit.get('summary') or {},
            'gates': audit.get('gates') or {},
        },
        'policy': {
            'retrospective_is_retained_evidence': True,
            'does_not_replace_openspec_or_decision_records': True,
            'candidate_branches_local_only': True,
        },
    }


def _render_retrospective_markdown(payload: Mapping[str, object]) -> str:
    lines = [
        f'# Experiment Retrospective: {payload.get("experiment_slug") or "unknown"}',
        '',
        f'- Winner: `{payload.get("winner_candidate") or ""}`',
        f'- Decision: {payload.get("decision_summary") or ""}',
        '',
        '## Evidence',
        '',
    ]
    artifact_refs = _mapping(payload.get('artifact_refs'))
    for key, value in artifact_refs.items():
        lines.append(f'- `{key}`: `{value}`')
    lines.extend(['', '## Lessons', ''])
    lessons = text_tuple(payload.get('lessons'))
    if lessons:
        lines.extend(f'- {lesson}' for lesson in lessons)
    else:
        lines.append('- None recorded.')
    lines.extend(['', '## Next Steps', ''])
    next_steps = text_tuple(payload.get('next_steps'))
    if next_steps:
        lines.extend(f'- {step}' for step in next_steps)
    else:
        lines.append('- None recorded.')
    return '\n'.join(lines).rstrip() + '\n'


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}
