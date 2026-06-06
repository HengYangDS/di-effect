"""Tests for experiment-lane audit CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.cli.experiment.audit as module
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _payload(*, status: str = 'ready_for_winner_absorption') -> Mapping[str, object]:
    return {
        'schema_version': 'di-effect.experiment-lane-audit.v1',
        'experiment_slug': 'map-probe',
        'overall_status': status,
        'summary': {
            'candidate_count': 2,
            'remote_publication_violation_count': 0,
            'missing_evidence_count': 0,
            'missing_disposition_count': 0 if status == 'ready_for_winner_absorption' else 1,
            'invalid_disposition_count': 0,
        },
        'rows': (),
    }


# ============================================================================
# Tests
# ============================================================================


def test_run_writes_audit_report_and_emits_summary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary = tmp_path / 'repo'
    primary.mkdir()
    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda current: current)
    monkeypatch.setattr(module, 'build_experiment_lane_audit', lambda *_args, **_kwargs: _payload())
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            experiment_slug='map-probe',
            winner_candidate='alpha',
            output_json_path='var/reports/audit.json',
            max_candidates=-1,
            strict=False,
        ),
        current_root=primary,
    )

    report_path = primary / 'var/reports/audit.json'
    payload = load_json_mapping_file(report_path)
    assert code == 0
    assert payload['overall_status'] == 'ready_for_winner_absorption'
    assert messages == [
        'Experiment audit: slug=map-probe status=ready_for_winner_absorption '
        f'candidates=2 remote_gaps=0 missing_evidence=0 missing_dispositions=0 invalid_dispositions=0 report={report_path}'
    ]


def test_run_returns_non_zero_in_strict_mode_when_audit_is_not_ready(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary = tmp_path / 'repo'
    primary.mkdir()
    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda current: current)
    monkeypatch.setattr(
        module,
        'build_experiment_lane_audit',
        lambda *_args, **_kwargs: _payload(status='needs_disposition'),
    )
    capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            experiment_slug='map-probe',
            winner_candidate='alpha',
            output_json_path='',
            max_candidates=-1,
            strict=True,
        ),
        current_root=primary,
    )

    assert code == 1
