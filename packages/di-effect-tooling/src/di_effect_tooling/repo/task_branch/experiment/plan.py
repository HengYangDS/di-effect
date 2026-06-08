"""Experiment-lane plan artifact projection.

Responsibility: load and validate the retained experiment-lane plan artifact.
Usage: import from comparison, audit, and mutation helpers before judging lane readiness.
Boundary: read-only JSON artifact projection; no worktree, branch, or control-plane mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.task_branch.experiment.status import experiment_plan_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import normalize_experiment_slug

# ============================================================================
# Types and Constants
# ============================================================================

EXPERIMENT_LANE_PLAN_SCHEMA_VERSION = 'di-effect.experiment-lane-plan.v1'

# ============================================================================
# Public API
# ============================================================================


def load_experiment_lane_plan_state(
    primary_root: Path,
    *,
    experiment_slug: str,
) -> Mapping[str, object]:
    """Return validated state for one experiment-lane plan artifact."""
    slug = normalize_experiment_slug(experiment_slug)
    ref = experiment_plan_report_ref(slug)
    path = primary_root / ref
    if not path.is_file():
        return _missing_plan_state(ref)
    try:
        payload = load_json_mapping(path)
    except (OSError, TypeError, ValueError) as exc:
        return {
            'ref': ref,
            'present': True,
            'valid': False,
            'state': 'invalid',
            'errors': (f'invalid_plan_json:{exc.__class__.__name__}',),
            'hypothesis_present': False,
            'success_criteria_count': 0,
            'evaluation_rubric_count': 0,
            'candidate_count': 0,
            'matrix_axis_count': 0,
            'single_candidate_justification_present': False,
            'payload': {},
        }
    errors = _plan_errors(payload, experiment_slug=slug)
    candidate_names = _text_tuple(payload.get('candidate_names'))
    matrix_axes = _mapping_sequence(payload.get('matrix_axes'))
    return {
        'ref': ref,
        'present': True,
        'valid': not errors,
        'state': 'present' if not errors else 'invalid',
        'errors': errors,
        'schema_version': str(payload.get('schema_version') or ''),
        'hypothesis_present': bool(str(payload.get('hypothesis') or '').strip()),
        'success_criteria_count': len(_text_tuple(payload.get('success_criteria'))),
        'evaluation_rubric_count': len(_text_tuple(payload.get('evaluation_rubric'))),
        'candidate_count': len(candidate_names),
        'candidate_names': candidate_names,
        'matrix_axis_count': len(matrix_axes),
        'matrix_axes': matrix_axes,
        'single_candidate_justification_present': bool(
            str(payload.get('single_candidate_justification') or '').strip()
        ),
        'payload': payload,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _missing_plan_state(ref: str) -> Mapping[str, object]:
    return {
        'ref': ref,
        'present': False,
        'valid': False,
        'state': 'missing',
        'errors': ('experiment_plan_missing',),
        'hypothesis_present': False,
        'success_criteria_count': 0,
        'evaluation_rubric_count': 0,
        'candidate_count': 0,
        'candidate_names': (),
        'matrix_axis_count': 0,
        'matrix_axes': (),
        'single_candidate_justification_present': False,
        'payload': {},
    }


def _plan_errors(
    payload: Mapping[str, object],
    *,
    experiment_slug: str,
) -> tuple[str, ...]:
    errors = []
    if str(payload.get('schema_version') or '') != EXPERIMENT_LANE_PLAN_SCHEMA_VERSION:
        errors.append('plan_schema_mismatch')
    if normalize_experiment_slug(str(payload.get('experiment_slug') or '')) != experiment_slug:
        errors.append('plan_experiment_slug_mismatch')
    if not str(payload.get('hypothesis') or '').strip():
        errors.append('plan_hypothesis_missing')
    if not _text_tuple(payload.get('success_criteria')):
        errors.append('plan_success_criteria_missing')
    if not _text_tuple(payload.get('evaluation_rubric')):
        errors.append('plan_evaluation_rubric_missing')
    return tuple(errors)


def _text_tuple(value: object) -> tuple[str, ...]:
    return tuple(str(item).strip() for item in _sequence(value) if str(item or '').strip())


def _mapping_sequence(value: object) -> tuple[Mapping[str, object], ...]:
    return tuple(_mapping(item) for item in _sequence(value) if _mapping(item))


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}
