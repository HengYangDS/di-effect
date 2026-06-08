"""Tests for experiment-lane plan artifact projection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.task_branch.experiment.plan as module
from tests._json import write_json_document_file

# ============================================================================
# Tests
# ============================================================================


def test_experiment_plan_state_reports_missing_plan(tmp_path: Path) -> None:
    payload = module.load_experiment_lane_plan_state(tmp_path, experiment_slug='map-probe')

    assert payload['state'] == 'missing'
    assert payload['valid'] is False
    assert payload['errors'] == ('experiment_plan_missing',)


def test_experiment_plan_state_validates_required_fields(tmp_path: Path) -> None:
    write_json_document_file(
        tmp_path / 'var/artifacts/experiments/map-probe/plan.json',
        {
            'schema_version': 'di-effect.experiment-lane-plan.v1',
            'experiment_slug': 'map-probe',
            'hypothesis': 'explicit registry reduces drift',
            'success_criteria': ('policy passes',),
            'evaluation_rubric': ('lowest absorption risk',),
            'candidate_names': ('alpha', 'beta'),
            'single_candidate_justification': '',
            'matrix_axes': ({'axis': 'model', 'values': ('explicit', 'derived')},),
        },
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )

    payload = module.load_experiment_lane_plan_state(tmp_path, experiment_slug='map-probe')

    assert payload['state'] == 'present'
    assert payload['valid'] is True
    assert payload['success_criteria_count'] == 1
    assert payload['evaluation_rubric_count'] == 1
    assert payload['candidate_names'] == ('alpha', 'beta')
    assert payload['matrix_axis_count'] == 1
