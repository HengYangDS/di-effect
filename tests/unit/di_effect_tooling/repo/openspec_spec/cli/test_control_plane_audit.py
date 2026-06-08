"""Tests for OpenSpec SDD control-plane audit evidence."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

import pytest

import di_effect_tooling.repo.openspec_spec.cli.control_plane_audit as control_plane_audit_module
import di_effect_tooling.repo.openspec_spec.control_plane_audit.residual as residual
from di_effect_core.runtime.clock.frozen import FrozenClock
from di_effect_tooling.repo.openspec_spec.control_plane_audit.integrity import (
    build_control_plane_audit_integrity,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.inventory import (
    build_control_plane_audit_rows,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.report import (
    build_control_plane_audit_payload,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.report import (
    render_control_plane_audit_markdown,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.row_contract import (
    REQUIRED_AUDIT_ROW_KEYS,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.row_contract import path_audit_row
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_artifact_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    build_audit_summary_base,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_bridge_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_owner_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_status_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_trace_summary
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file

if TYPE_CHECKING:
    from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write_minimal_openspec_control_plane(root: Path) -> None:
    spec_root = root / 'openspec' / 'specs' / 'openspec-validation'
    spec_root.mkdir(parents=True)
    (spec_root / 'spec.md').write_text('# Openspec Validation Specification\n', encoding='utf-8')
    write_toml_text_file(spec_root / 'capability.toml', 'family = "spec-governance"\n')
    changes_root = root / 'openspec' / 'changes'
    (changes_root / 'demo').mkdir(parents=True)
    (changes_root / 'archive' / '2026-06-06-demo').mkdir(parents=True)
    (root / 'openspec' / 'specs' / 'README.md').write_text('# Specs\n', encoding='utf-8')
    facet_policy = root / '.config' / 'tooling' / 'repo' / 'openspec_dynamic_facets.toml'
    facet_policy.parent.mkdir(parents=True)
    write_toml_text_file(facet_policy, '[facets]\n')


def _disable_reexec(monkeypatch: pytest.MonkeyPatch, module: object) -> None:  # noqa: ANN001
    monkeypatch.setattr(
        module,
        'maybe_reexec_module_in_host_env',
        lambda module_name, argv, *, root, reexec_env, env=None: None,
    )


def _classes(payload: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    raw = payload.get('boundary_classes', ())
    assert isinstance(raw, list)
    return tuple(cast('Mapping[str, object]', item) for item in raw if isinstance(item, dict))


def _rows(payload: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    raw = payload.get('rows', ())
    assert isinstance(raw, list)
    return tuple(cast('Mapping[str, object]', item) for item in raw if isinstance(item, dict))


def _summary(payload: Mapping[str, object]) -> Mapping[str, object]:
    raw = payload.get('summary', {})
    assert isinstance(raw, dict)
    return cast('Mapping[str, object]', raw)


def _trace_summary(payload: Mapping[str, object]) -> Mapping[str, object]:
    raw = payload.get('trace_summary', {})
    assert isinstance(raw, dict)
    return cast('Mapping[str, object]', raw)


def _owner_summary(payload: Mapping[str, object]) -> Mapping[str, object]:
    raw = payload.get('owner_summary', {})
    assert isinstance(raw, dict)
    return cast('Mapping[str, object]', raw)


def _artifact_summary(payload: Mapping[str, object]) -> Mapping[str, object]:
    raw = payload.get('artifact_summary', {})
    assert isinstance(raw, dict)
    return cast('Mapping[str, object]', raw)


def _bridge_summary(payload: Mapping[str, object]) -> Mapping[str, object]:
    raw = payload.get('bridge_summary', {})
    assert isinstance(raw, dict)
    return cast('Mapping[str, object]', raw)


# ============================================================================
# Tests
# ============================================================================


def test_control_plane_audit_cli_declares_command_plane_contract() -> None:
    assert (
        build_command_plane_tool_text('repo.openspec.control-plane-audit')
        == 'di-effect repo openspec control-plane-audit'
    )
    assert control_plane_audit_module.app is not None
    assert callable(control_plane_audit_module.main)


def test_control_plane_audit_payload_groups_traceable_read_only_rows(tmp_path: Path) -> None:
    _write_minimal_openspec_control_plane(tmp_path)

    payload = build_control_plane_audit_payload(tmp_path, generated_at='2026-06-06T00:00:00Z')

    rows = _rows(payload)
    summary = _summary(payload)
    trace_summary = _trace_summary(payload)
    owner_summary = _owner_summary(payload)
    artifact_summary = _artifact_summary(payload)
    bridge_summary = _bridge_summary(payload)
    boundary_classes = {
        str(boundary_class['id']): boundary_class for boundary_class in _classes(payload)
    }
    assert payload['schema_version'] == 11
    assert payload['generated_at'] == '2026-06-06T00:00:00Z'
    assert summary['boundary_class_count'] == 4
    assert summary['row_count'] == len(rows)
    assert summary['gap_count'] == 0
    assert summary['review_count'] == 4
    assert summary['integrity_status'] == 'passed'
    assert summary['integrity_issue_count'] == 0
    assert summary['residual_disposition_count'] == 4
    assert summary['resolution_channel_count'] == 3
    assert payload['integrity']['status'] == 'passed'
    assert payload['integrity']['issue_count'] == 0
    assert trace_summary == {
        'row_count': 23,
        'trace_kinds': {
            'command': 17,
            'path': 6,
        },
    }
    assert owner_summary == {
        'owner_capability_count': 2,
        'owners': {
            'openspec-validation': {
                'row_count': 20,
                'covered_count': 16,
                'gap_count': 0,
                'review_count': 4,
            },
            'taxonomy-governance': {
                'row_count': 3,
                'covered_count': 3,
                'gap_count': 0,
                'review_count': 0,
            },
        },
    }
    assert artifact_summary == {
        'row_count': 7,
        'artifact_count': 10,
        'artifact_paths': {
            'openspec/changes/': 1,
            'openspec/changes/archive/': 1,
            'openspec/specs/': 1,
            'openspec/specs/README.md': 1,
            'var/artifacts/openspec/control_plane_audit.json': 1,
            'var/artifacts/openspec/control_plane_audit.md': 1,
            'var/artifacts/openspec/profile_repair_plan.json': 1,
            'var/artifacts/openspec/profile_repair_plan.md': 1,
            'var/artifacts/openspec/routing_signals.json': 1,
            'var/artifacts/openspec/routing_signals.md': 1,
        },
    }
    assert bridge_summary == {
        'row_count': 23,
        'lifecycle_stages': {
            'projection_generation': 4,
            'review_closeout': 4,
            'truth_authoring': 5,
            'validation_gate': 10,
        },
        'facet_dimensions': {
            'facet:authority': 5,
            'facet:consumer': 8,
            'facet:execution': 10,
            'facet:lifecycle': 9,
            'facet:surface': 14,
        },
    }
    assert payload['residual_summary'] == {
        'row_count': 4,
        'dispositions': {
            residual.RESIDUAL_DISPOSITION_ADOPTION_EVIDENCE: 1,
            residual.RESIDUAL_DISPOSITION_ARCHIVE_RETAINED: 1,
            residual.RESIDUAL_DISPOSITION_LIFECYCLE_CLOSEOUT: 1,
            residual.RESIDUAL_DISPOSITION_PROJECTION_REGENERATION: 1,
        },
        'resolution_channels': {
            residual.RESOLUTION_CHANNEL_LIFECYCLE_CLOSEOUT: 1,
            residual.RESOLUTION_CHANNEL_PROJECTION_REGENERATION: 1,
            residual.RESOLUTION_CHANNEL_ROUTING_REVIEW: 2,
        },
    }
    assert set(boundary_classes) == {
        'mutable_truth',
        'derived_projection',
        'validation_gate',
        'residual_review_signal',
    }
    assert all(row['audit_mutation_allowed'] is False for row in rows)
    assert all(str(row.get('boundary_rationale', '')).strip() for row in rows)
    assert all(str(row.get('lifecycle_stage', '')).strip() for row in rows)
    assert all(row.get('facet_dimensions') for row in rows)
    assert all(
        row.get('boundary_rationale')
        == boundary_classes[str(row.get('boundary_class'))]['description']
        for row in rows
    )
    assert all(row.get('coverage_status') in {'covered', 'review'} for row in rows)
    assert all(row.get('path') or row.get('command') for row in rows)
    assert all(row.get('trace_kind') in {'command', 'path'} for row in rows)
    assert all(str(row.get(str(row.get('trace_kind')), '')).strip() for row in rows)
    assert any(row['id'] == 'sdd-control-plane-audit-report' for row in rows)
    assert any(
        row.get('review_classification') == 'residual_signal'
        for row in _rows(boundary_classes['residual_review_signal'])
    )
    residual_rows = tuple(_rows(boundary_classes['residual_review_signal']))
    assert {row.get('residual_disposition') for row in residual_rows} == {
        residual.RESIDUAL_DISPOSITION_ARCHIVE_RETAINED,
        residual.RESIDUAL_DISPOSITION_ADOPTION_EVIDENCE,
        residual.RESIDUAL_DISPOSITION_PROJECTION_REGENERATION,
        residual.RESIDUAL_DISPOSITION_LIFECYCLE_CLOSEOUT,
    }
    assert all(
        row.get('resolution_channel') in residual.RESOLUTION_CHANNELS for row in residual_rows
    )
    assert all(str(row.get('closure_action', '')).strip() for row in residual_rows)


def test_control_plane_audit_payload_rows_use_canonical_inventory(tmp_path: Path) -> None:
    _write_minimal_openspec_control_plane(tmp_path)

    payload = build_control_plane_audit_payload(tmp_path, generated_at='2026-06-06T00:00:00Z')

    assert _rows(payload) == build_control_plane_audit_rows(tmp_path)


def test_control_plane_audit_row_contract_builders_publish_required_fields() -> None:
    row = path_audit_row(
        'demo',
        'mutable_truth',
        'Demo',
        'Demo role',
        'openspec/specs/demo/spec.md',
        owner_capability='openspec-validation',
        observed_count=1,
    )

    assert row.keys() >= REQUIRED_AUDIT_ROW_KEYS
    assert row['audit_mutation_allowed'] is False
    assert row['mutation_authority'] == 'explicit OpenSpec change lifecycle'
    assert row['boundary_rationale'] == ''
    assert row['lifecycle_stage'] == ''
    assert row['facet_dimensions'] == []
    assert row['trace_kind'] == 'path'
    assert row['coverage_status'] == 'covered'


def test_control_plane_audit_markdown_renders_boundary_sections(tmp_path: Path) -> None:
    _write_minimal_openspec_control_plane(tmp_path)
    payload = build_control_plane_audit_payload(tmp_path, generated_at='2026-06-06T00:00:00Z')

    rendered = render_control_plane_audit_markdown(payload)

    assert 'OpenSpec SDD Control Plane Audit' in rendered
    assert '## Mutable Truth' in rendered
    assert '## Derived Projection' in rendered
    assert '## Validation Gate' in rendered
    assert '## Residual Review Signal' in rendered
    assert '## Integrity' in rendered
    assert '## Trace Summary' in rendered
    assert '## Owner Summary' in rendered
    assert '## Artifact Summary' in rendered
    assert '## Lifecycle/Facet Bridge Summary' in rendered
    assert '## Residual Summary' in rendered
    assert '| Status | passed |' in rendered
    assert '| command | 17 |' in rendered
    assert '| path | 6 |' in rendered
    assert '| openspec-validation | 20 | 16 | 0 | 4 |' in rendered
    assert '| Artifact references | 10 |' in rendered
    assert '| var/artifacts/openspec/control_plane_audit.json | 1 |' in rendered
    assert '| validation_gate | 10 |' in rendered
    assert '| facet:surface | 14 |' in rendered
    assert f'| {residual.RESOLUTION_CHANNEL_ROUTING_REVIEW} | 2 |' in rendered
    assert (
        '| Item | Status | Role | Boundary Rationale | Trace | Audit Mutation | Disposition |'
        in rendered
    )
    assert 'Surfaces that own OpenSpec requirements' in rendered
    assert residual.RESIDUAL_DISPOSITION_ARCHIVE_RETAINED in rendered
    assert '| Covered rows |' in rendered
    assert '| Gap rows | 0 |' in rendered
    assert 'di-effect repo openspec control-plane-audit' in rendered


def test_control_plane_audit_payload_reports_required_surface_gaps(tmp_path: Path) -> None:
    _write_minimal_openspec_control_plane(tmp_path)
    (tmp_path / '.config' / 'tooling' / 'repo' / 'openspec_dynamic_facets.toml').unlink()

    payload = build_control_plane_audit_payload(tmp_path, generated_at='2026-06-06T00:00:00Z')
    summary = _summary(payload)

    rows_by_id = {str(row['id']): row for row in _rows(payload)}
    facet_policy = rows_by_id['dynamic-facet-policy']
    assert facet_policy['coverage_status'] == 'gap'
    assert facet_policy['observed_count'] == 0
    assert facet_policy['required_count'] == 1
    assert summary['gap_count'] == 1
    assert summary['review_count'] == 4


def test_control_plane_audit_integrity_reports_shape_issues() -> None:
    integrity = build_control_plane_audit_integrity(
        (
            {
                'id': 'duplicate',
                'boundary_class': 'mutable_truth',
                'coverage_status': 'covered',
                'audit_mutation_allowed': False,
            },
            {
                'id': 'duplicate',
                'boundary_class': 'unknown',
                'command': 'di-effect repo openspec demo',
                'trace_kind': 'command',
                'coverage_status': 'unknown',
                'audit_mutation_allowed': True,
            },
            {
                'boundary_class': '',
                'path': 'openspec/specs/demo/spec.md',
                'trace_kind': 'path',
                'coverage_status': 'review',
            },
            {
                'id': 'residual',
                'boundary_class': 'mutable_truth',
                'command': 'di-effect repo openspec demo',
                'trace_kind': 'command',
                'coverage_status': 'review',
                'audit_mutation_allowed': False,
                'review_classification': residual.RESIDUAL_REVIEW_CLASSIFICATION,
                'residual_disposition': 'unknown',
            },
        ),
        boundary_class_ids=('mutable_truth',),
    )

    assert integrity['status'] == 'review'
    assert integrity['issue_count'] == 23
    assert integrity['checks'] == {
        'row_ids_unique': False,
        'boundary_classes_known': False,
        'boundary_rationale_present': False,
        'bridge_metadata_present': False,
        'bridge_metadata_known': True,
        'rows_traceable': False,
        'trace_summary_matches_rows': False,
        'owner_summary_matches_rows': True,
        'artifact_summary_matches_rows': True,
        'bridge_summary_matches_rows': True,
        'coverage_status_known': False,
        'audit_mutation_disallowed': False,
        'residual_disposition_known': False,
        'residual_resolution_channel_allowed': True,
        'residual_summary_matches_rows': True,
        'summary_surfaces_match_rows': True,
    }
    assert integrity['duplicate_row_ids'] == ['duplicate']
    assert integrity['rows_without_id'] == ['<missing-id>#3']
    assert integrity['unknown_boundary_classes'] == ['unknown']
    assert integrity['rows_without_boundary_class'] == ['<missing-id>#3']
    assert integrity['rows_without_boundary_rationale'] == [
        'duplicate#1',
        'duplicate#2',
        '<missing-id>#3',
        'residual#4',
    ]
    assert integrity['rows_without_lifecycle_stage'] == [
        'duplicate#1',
        'duplicate#2',
        '<missing-id>#3',
        'residual#4',
    ]
    assert integrity['rows_without_facet_dimensions'] == [
        'duplicate#1',
        'duplicate#2',
        '<missing-id>#3',
        'residual#4',
    ]
    assert integrity['rows_with_unknown_lifecycle_stage'] == []
    assert integrity['rows_with_unknown_facet_dimensions'] == []
    assert integrity['rows_without_trace'] == ['duplicate#1']
    assert integrity['rows_without_known_trace_kind'] == ['duplicate#1']
    assert integrity['rows_with_trace_kind_mismatch'] == []
    assert integrity['rows_without_status'] == ['duplicate#2']
    assert integrity['rows_without_mutation_policy'] == ['duplicate#2', '<missing-id>#3']
    assert integrity['rows_with_unknown_residual_disposition'] == ['residual#4']
    assert integrity['rows_with_unknown_resolution_channel'] == ['residual#4']
    assert integrity['rows_with_invalid_residual_resolution_channel'] == []
    assert integrity['residual_summary_mismatches'] == []
    assert integrity['trace_summary_mismatches'] == []
    assert integrity['owner_summary_mismatches'] == []
    assert integrity['artifact_summary_mismatches'] == []
    assert integrity['bridge_summary_mismatches'] == []
    assert integrity['summary_surface_mismatches'] == []


def test_control_plane_audit_integrity_reports_residual_summary_mismatches() -> None:
    row = {
        'id': 'residual',
        'boundary_class': 'mutable_truth',
        'command': 'di-effect repo openspec demo',
        'trace_kind': 'command',
        'coverage_status': 'review',
        'boundary_rationale': BOUNDARY_RATIONALE,
        'lifecycle_stage': LIFECYCLE_STAGE,
        'facet_dimensions': FACET_DIMENSIONS,
        'audit_mutation_allowed': False,
        'review_classification': residual.RESIDUAL_REVIEW_CLASSIFICATION,
        'residual_disposition': residual.RESIDUAL_DISPOSITION_ARCHIVE_RETAINED,
        'resolution_channel': residual.RESOLUTION_CHANNEL_ROUTING_REVIEW,
    }

    integrity = build_control_plane_audit_integrity(
        (row,),
        boundary_class_ids=('mutable_truth',),
        residual_summary={
            'row_count': 2,
            'dispositions': {},
            'resolution_channels': {},
        },
    )

    assert integrity['status'] == 'review'
    assert integrity['issue_count'] == 3
    assert integrity['checks']['residual_summary_matches_rows'] is False
    assert integrity['checks']['boundary_rationale_present'] is True
    assert integrity['checks']['bridge_metadata_present'] is True
    assert integrity['checks']['bridge_metadata_known'] is True
    assert integrity['checks']['trace_summary_matches_rows'] is True
    assert integrity['checks']['owner_summary_matches_rows'] is True
    assert integrity['checks']['artifact_summary_matches_rows'] is True
    assert integrity['checks']['summary_surfaces_match_rows'] is True
    assert integrity['residual_summary_mismatches'] == [
        'row_count',
        'dispositions',
        'resolution_channels',
    ]


def test_control_plane_audit_integrity_reports_boundary_rationale_and_residual_combo_issues() -> (
    None
):
    rows = (
        {
            'id': 'missing-rationale',
            'boundary_class': 'mutable_truth',
            'command': 'di-effect repo openspec demo',
            'trace_kind': 'command',
            'coverage_status': 'covered',
            'lifecycle_stage': LIFECYCLE_STAGE,
            'facet_dimensions': FACET_DIMENSIONS,
            'audit_mutation_allowed': False,
        },
        {
            'id': 'invalid-combo',
            'boundary_class': 'mutable_truth',
            'command': 'di-effect repo openspec demo',
            'trace_kind': 'command',
            'coverage_status': 'review',
            'boundary_rationale': BOUNDARY_RATIONALE,
            'lifecycle_stage': LIFECYCLE_STAGE,
            'facet_dimensions': FACET_DIMENSIONS,
            'audit_mutation_allowed': False,
            'review_classification': residual.RESIDUAL_REVIEW_CLASSIFICATION,
            'residual_disposition': residual.RESIDUAL_DISPOSITION_ARCHIVE_RETAINED,
            'resolution_channel': residual.RESOLUTION_CHANNEL_PROJECTION_REGENERATION,
        },
    )

    integrity = build_control_plane_audit_integrity(
        rows,
        boundary_class_ids=('mutable_truth',),
    )

    assert integrity['status'] == 'review'
    assert integrity['issue_count'] == 2
    assert integrity['checks']['boundary_rationale_present'] is False
    assert integrity['checks']['bridge_metadata_present'] is True
    assert integrity['checks']['bridge_metadata_known'] is True
    assert integrity['checks']['residual_disposition_known'] is True
    assert integrity['checks']['residual_resolution_channel_allowed'] is False
    assert integrity['rows_without_boundary_rationale'] == ['missing-rationale#1']
    assert integrity['rows_with_invalid_residual_resolution_channel'] == ['invalid-combo#2']


def test_control_plane_audit_integrity_reports_bridge_summary_and_token_issues() -> None:
    rows = (
        {
            'id': 'unknown-bridge',
            'boundary_class': 'mutable_truth',
            'command': 'di-effect repo openspec demo',
            'trace_kind': 'command',
            'coverage_status': 'covered',
            'boundary_rationale': BOUNDARY_RATIONALE,
            'lifecycle_stage': 'unknown_stage',
            'facet_dimensions': ['facet:unknown'],
            'audit_mutation_allowed': False,
        },
    )
    bridge_summary = build_bridge_summary(rows)
    bridge_summary['row_count'] = 2

    integrity = build_control_plane_audit_integrity(
        rows,
        boundary_class_ids=('mutable_truth',),
        bridge_summary=bridge_summary,
    )

    assert integrity['status'] == 'review'
    assert integrity['issue_count'] == 3
    assert integrity['checks']['bridge_metadata_present'] is True
    assert integrity['checks']['bridge_metadata_known'] is False
    assert integrity['checks']['bridge_summary_matches_rows'] is False
    assert integrity['rows_with_unknown_lifecycle_stage'] == ['unknown-bridge#1']
    assert integrity['rows_with_unknown_facet_dimensions'] == ['unknown-bridge#1']
    assert integrity['bridge_summary_mismatches'] == ['row_count']


def test_control_plane_audit_integrity_reports_owner_and_artifact_summary_mismatches() -> None:
    rows = (
        {
            'id': 'owned',
            'boundary_class': 'mutable_truth',
            'command': 'di-effect repo openspec demo',
            'trace_kind': 'command',
            'coverage_status': 'covered',
            'boundary_rationale': BOUNDARY_RATIONALE,
            'lifecycle_stage': LIFECYCLE_STAGE,
            'facet_dimensions': FACET_DIMENSIONS,
            'audit_mutation_allowed': False,
            'owner_capability': 'openspec-validation',
            'related_paths': ['var/artifacts/openspec/demo.json'],
        },
    )
    owner_summary = build_owner_summary(rows)
    owner_summary['owner_capability_count'] = 2
    artifact_summary = build_artifact_summary(rows)
    artifact_summary['artifact_count'] = 2

    integrity = build_control_plane_audit_integrity(
        rows,
        boundary_class_ids=('mutable_truth',),
        artifact_summary=artifact_summary,
        owner_summary=owner_summary,
    )

    assert integrity['status'] == 'review'
    assert integrity['issue_count'] == 2
    assert integrity['checks']['boundary_rationale_present'] is True
    assert integrity['checks']['bridge_metadata_present'] is True
    assert integrity['checks']['bridge_metadata_known'] is True
    assert integrity['checks']['trace_summary_matches_rows'] is True
    assert integrity['checks']['owner_summary_matches_rows'] is False
    assert integrity['checks']['artifact_summary_matches_rows'] is False
    assert integrity['checks']['residual_summary_matches_rows'] is True
    assert integrity['owner_summary_mismatches'] == ['owner_summary.owner_capability_count']
    assert integrity['artifact_summary_mismatches'] == ['artifact_summary.artifact_count']


def test_control_plane_audit_integrity_reports_summary_surface_mismatches() -> None:
    row = {
        'id': 'covered',
        'boundary_class': 'mutable_truth',
        'command': 'di-effect repo openspec demo',
        'trace_kind': 'command',
        'coverage_status': 'covered',
        'boundary_rationale': BOUNDARY_RATIONALE,
        'lifecycle_stage': LIFECYCLE_STAGE,
        'facet_dimensions': FACET_DIMENSIONS,
        'audit_mutation_allowed': False,
    }
    rows = (row,)
    residual_summary = {
        'row_count': 0,
        'dispositions': {},
        'resolution_channels': {},
    }
    top_level_summary = build_audit_summary_base(
        rows,
        boundary_class_ids=('mutable_truth',),
        residual_summary=residual_summary,
    )
    top_level_summary['row_count'] = 2
    boundary_summary = build_status_summary(rows)
    boundary_summary['covered_count'] = 0

    integrity = build_control_plane_audit_integrity(
        rows,
        boundary_class_ids=('mutable_truth',),
        residual_summary=residual_summary,
        top_level_summary=top_level_summary,
        boundary_class_summaries={'mutable_truth': boundary_summary},
    )

    assert integrity['status'] == 'review'
    assert integrity['issue_count'] == 2
    assert integrity['checks']['boundary_rationale_present'] is True
    assert integrity['checks']['bridge_metadata_present'] is True
    assert integrity['checks']['bridge_metadata_known'] is True
    assert integrity['checks']['trace_summary_matches_rows'] is True
    assert integrity['checks']['owner_summary_matches_rows'] is True
    assert integrity['checks']['artifact_summary_matches_rows'] is True
    assert integrity['checks']['summary_surfaces_match_rows'] is False
    assert integrity['summary_surface_mismatches'] == [
        'summary.row_count',
        'boundary_classes.mutable_truth.covered_count',
    ]


def test_control_plane_audit_integrity_reports_trace_kind_shape_issues() -> None:
    rows = (
        {
            'id': 'wrong-kind',
            'boundary_class': 'mutable_truth',
            'command': 'di-effect repo openspec demo',
            'trace_kind': 'path',
            'coverage_status': 'covered',
            'boundary_rationale': BOUNDARY_RATIONALE,
            'lifecycle_stage': LIFECYCLE_STAGE,
            'facet_dimensions': FACET_DIMENSIONS,
            'audit_mutation_allowed': False,
        },
        {
            'id': 'unknown-kind',
            'boundary_class': 'mutable_truth',
            'command': 'di-effect repo openspec demo',
            'trace_kind': 'url',
            'coverage_status': 'covered',
            'boundary_rationale': BOUNDARY_RATIONALE,
            'lifecycle_stage': LIFECYCLE_STAGE,
            'facet_dimensions': FACET_DIMENSIONS,
            'audit_mutation_allowed': False,
        },
    )

    integrity = build_control_plane_audit_integrity(
        rows,
        boundary_class_ids=('mutable_truth',),
    )

    assert integrity['status'] == 'review'
    assert integrity['issue_count'] == 2
    assert integrity['checks']['boundary_rationale_present'] is True
    assert integrity['checks']['bridge_metadata_present'] is True
    assert integrity['checks']['bridge_metadata_known'] is True
    assert integrity['checks']['rows_traceable'] is True
    assert integrity['checks']['trace_summary_matches_rows'] is False
    assert integrity['rows_without_known_trace_kind'] == ['unknown-kind#2']
    assert integrity['rows_with_trace_kind_mismatch'] == ['wrong-kind#1']
    assert integrity['trace_summary_mismatches'] == []


def test_control_plane_audit_integrity_reports_trace_summary_mismatches() -> None:
    rows = (
        {
            'id': 'path',
            'boundary_class': 'mutable_truth',
            'path': 'openspec/specs/demo/spec.md',
            'trace_kind': 'path',
            'coverage_status': 'covered',
            'boundary_rationale': BOUNDARY_RATIONALE,
            'lifecycle_stage': LIFECYCLE_STAGE,
            'facet_dimensions': FACET_DIMENSIONS,
            'audit_mutation_allowed': False,
        },
        {
            'id': 'command',
            'boundary_class': 'mutable_truth',
            'command': 'di-effect repo openspec demo',
            'trace_kind': 'command',
            'coverage_status': 'covered',
            'boundary_rationale': BOUNDARY_RATIONALE,
            'lifecycle_stage': LIFECYCLE_STAGE,
            'facet_dimensions': FACET_DIMENSIONS,
            'audit_mutation_allowed': False,
        },
    )
    trace_summary = build_trace_summary(rows)
    trace_summary['trace_kinds'] = {'command': 2, 'path': 1}

    integrity = build_control_plane_audit_integrity(
        rows,
        boundary_class_ids=('mutable_truth',),
        trace_summary=trace_summary,
    )

    assert integrity['status'] == 'review'
    assert integrity['issue_count'] == 1
    assert integrity['checks']['boundary_rationale_present'] is True
    assert integrity['checks']['bridge_metadata_present'] is True
    assert integrity['checks']['bridge_metadata_known'] is True
    assert integrity['checks']['trace_summary_matches_rows'] is False
    assert integrity['rows_without_known_trace_kind'] == []
    assert integrity['rows_with_trace_kind_mismatch'] == []
    assert integrity['trace_summary_mismatches'] == ['trace_kinds']


def test_control_plane_audit_main_reexecs_with_output_overrides_and_runtime_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}
    config_path = tmp_path / 'repo.toml'
    write_toml_text_file(config_path, '[local]\n')

    monkeypatch.setattr(control_plane_audit_module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(
        module_name: str,
        argv: Sequence[str],
        *,
        root: Path,
        reexec_env: str,
        env: object = None,
    ) -> int:
        del env
        calls['module_name'] = module_name
        calls['argv'] = tuple(argv)
        calls['root'] = root
        calls['reexec_env'] = reexec_env
        return 17

    monkeypatch.setattr(control_plane_audit_module, 'maybe_reexec_module_in_host_env', _fake_reexec)

    assert (
        control_plane_audit_module.main(
            [
                '--output-json',
                'var/artifacts/openspec/control_plane_audit.custom.json',
                '--output-markdown',
                'var/artifacts/openspec/control_plane_audit.custom.md',
                '--config',
                str(config_path),
                '--config-section',
                'local',
                '--log-json',
            ]
        )
        == 17
    )
    assert calls == {
        'module_name': 'di_effect_tooling.repo.openspec_spec.cli.control_plane_audit',
        'argv': (
            '--output-json',
            'var/artifacts/openspec/control_plane_audit.custom.json',
            '--output-markdown',
            'var/artifacts/openspec/control_plane_audit.custom.md',
            '--config',
            str(config_path),
            '--config-section',
            'local',
            '--log-json',
        ),
        'root': tmp_path,
        'reexec_env': 'DI_EFFECT_REPO_OPENSPEC_CONTROL_PLANE_AUDIT_REEXEC',
    }


def test_control_plane_audit_run_writes_json_and_markdown_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_minimal_openspec_control_plane(tmp_path)
    monkeypatch.setattr(control_plane_audit_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, control_plane_audit_module)
    output_json = 'var/artifacts/openspec/control_plane_audit.test.json'
    output_markdown = 'var/artifacts/openspec/control_plane_audit.test.md'
    args = TestNamespace(
        output_json=output_json,
        output_markdown=output_markdown,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    exit_code = control_plane_audit_module._run(  # noqa: SLF001
        cast('RuntimeNamespace', args),
        clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=7.0),
    )

    payload = load_json_mapping_file(tmp_path / Path(output_json))
    summary = _summary(payload)
    rendered = (tmp_path / Path(output_markdown)).read_text(encoding='utf-8')

    assert exit_code == 0
    assert payload['schema_version'] == 11
    assert payload['generated_at'] == '2023-11-14T22:13:20Z'
    assert summary['boundary_class_count'] == 4
    assert summary['mutable_truth'] == 5
    assert summary['gap_count'] == 0
    assert summary['review_count'] == 4
    assert summary['integrity_status'] == 'passed'
    assert summary['integrity_issue_count'] == 0
    assert summary['residual_disposition_count'] == 4
    assert summary['resolution_channel_count'] == 3
    assert payload['integrity']['status'] == 'passed'
    assert payload['integrity']['issue_count'] == 0
    assert _trace_summary(payload) == {
        'row_count': 23,
        'trace_kinds': {
            'command': 17,
            'path': 6,
        },
    }
    assert _owner_summary(payload)['owner_capability_count'] == 2
    assert _artifact_summary(payload)['artifact_count'] == 10
    assert _bridge_summary(payload)['row_count'] == 23
    assert all(row['audit_mutation_allowed'] is False for row in _rows(payload))
    assert all(str(row.get('boundary_rationale', '')).strip() for row in _rows(payload))
    assert all(str(row.get('lifecycle_stage', '')).strip() for row in _rows(payload))
    assert all(row.get('facet_dimensions') for row in _rows(payload))
    assert all(row.get('coverage_status') in {'covered', 'review'} for row in _rows(payload))
    assert all(
        row.get('residual_disposition') in residual.RESIDUAL_DISPOSITIONS
        for row in _rows(payload)
        if row.get('review_classification') == residual.RESIDUAL_REVIEW_CLASSIFICATION
    )
    assert 'OpenSpec SDD Control Plane Audit' in rendered
    assert '## Integrity' in rendered
    assert '## Trace Summary' in rendered
    assert '## Owner Summary' in rendered
    assert '## Artifact Summary' in rendered
    assert '## Lifecycle/Facet Bridge Summary' in rendered
    assert residual.RESIDUAL_DISPOSITION_LIFECYCLE_CLOSEOUT in rendered
    assert '| Review rows | 4 |' in rendered
    assert 'di-effect repo openspec check change-completeness' in rendered


# ============================================================================
# Module State
# ============================================================================

BOUNDARY_RATIONALE = 'test boundary rationale'
LIFECYCLE_STAGE = 'truth_authoring'
FACET_DIMENSIONS = ('facet:authority',)
