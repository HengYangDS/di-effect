"""Agent harness status report projection.

Responsibility: build a read-only status projection from the agent harness surface map.
Usage: import from CLI surfaces and focused tests that need bounded harness status.
Boundary: read-only map projection only; no repository mutation, scoring, or runtime state writes.
"""

# ============================================================================
# Imports
# ============================================================================

from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map import (
    MAP_REL_PATH,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map import (
    collect_agent_harness_surface_map_issues,
)

# ============================================================================
# Types and Constants
# ============================================================================

REPORT_SCHEMA_VERSION = 13
REPORT_STATUS_INVALID = 'invalid'
REPORT_STATUS_CLOSED = 'closed'
REPORT_STATUS_OPEN_RESIDUE = 'open_residue'

# ============================================================================
# Public API
# ============================================================================


def build_agent_harness_status_report(root: Path) -> dict[str, object]:
    """Return one read-only harness status report for ``root``."""
    validation_issues = tuple(collect_agent_harness_surface_map_issues(root))
    payload = _load_map_payload(root)
    if payload is None:
        return _invalid_report(validation_issues)

    surface_families = _mapping_list(payload.get('surface_families'))
    external_references = _mapping_list(payload.get('external_reference_models'))
    external_mechanism_coverage = _external_mechanism_coverage(external_references)
    conversation_constraints = _mapping_list(payload.get('conversation_constraints'))
    completeness_tests = _mapping_list(payload.get('completeness_tests'))
    coverage_findings = _mapping_list(payload.get('coverage_findings'))
    residue_rows = _mapping_list(payload.get('residue_status'))
    maintenance_questions = _mapping_list(payload.get('maintenance_questions'))
    review_triggers = _mapping_list(payload.get('review_triggers'))
    feedback_loops = _mapping_list(payload.get('feedback_loops'))
    open_residue = tuple(row for row in residue_rows if _string(row.get('status')) == 'open')
    status = _report_status(validation_issues=validation_issues, open_residue=open_residue)
    authority = _mapping(payload.get('authority'))
    return {
        'schema_version': REPORT_SCHEMA_VERSION,
        'source_map_ref': MAP_REL_PATH.as_posix(),
        'map_schema_version': _integer_or_none(payload.get('schema_version')),
        'status': status,
        'authority': dict(authority),
        'thesis': _string(payload.get('thesis')),
        'map_last_updated': _string(payload.get('last_updated')),
        'tao_chain': _string_tuple(payload.get('tao_chain')),
        'summary': _summary(
            payload,
            surface_families=surface_families,
            external_references=external_references,
            external_mechanism_coverage=external_mechanism_coverage,
            residue_rows=residue_rows,
            validation_issues=validation_issues,
        ),
        'surface_families': tuple(_surface_projection(row) for row in surface_families),
        'external_reference_models': tuple(
            _external_reference_projection(row) for row in external_references
        ),
        'external_mechanism_coverage': external_mechanism_coverage,
        'conversation_constraints': tuple(
            _conversation_constraint_projection(row) for row in conversation_constraints
        ),
        'completeness_tests': tuple(
            _completeness_test_projection(row) for row in completeness_tests
        ),
        'coverage_findings': tuple(_coverage_finding_projection(row) for row in coverage_findings),
        'maintenance_questions': tuple(
            _maintenance_question_projection(row) for row in maintenance_questions
        ),
        'review_triggers': tuple(_review_trigger_projection(row) for row in review_triggers),
        'feedback_loops': tuple(_feedback_loop_projection(row) for row in feedback_loops),
        'residue_status': tuple(_residue_projection(row) for row in residue_rows),
        'open_residue': tuple(_residue_projection(row) for row in open_residue),
        'validation_issues': validation_issues,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _invalid_report(validation_issues: tuple[str, ...]) -> dict[str, object]:
    return {
        'schema_version': REPORT_SCHEMA_VERSION,
        'source_map_ref': MAP_REL_PATH.as_posix(),
        'map_schema_version': None,
        'status': REPORT_STATUS_INVALID,
        'authority': {},
        'thesis': '',
        'map_last_updated': '',
        'tao_chain': (),
        'summary': {
            'surface_family_count': 0,
            'external_reference_count': 0,
            'external_mechanism_facet_count': 0,
            'conversation_constraint_count': 0,
            'completeness_test_count': 0,
            'coverage_finding_count': 0,
            'maintenance_question_count': 0,
            'unresolved_maintenance_question_count': 0,
            'decided_maintenance_question_count': 0,
            'deferred_maintenance_question_count': 0,
            'review_trigger_count': 0,
            'feedback_loop_count': 0,
            'surface_proof_lane_ref_count': 0,
            'residue_counts': {},
            'open_residue_count': 0,
            'validation_issue_count': len(validation_issues),
        },
        'surface_families': (),
        'external_reference_models': (),
        'external_mechanism_coverage': (),
        'conversation_constraints': (),
        'completeness_tests': (),
        'coverage_findings': (),
        'maintenance_questions': (),
        'review_triggers': (),
        'feedback_loops': (),
        'residue_status': (),
        'open_residue': (),
        'validation_issues': validation_issues,
    }


def _load_map_payload(root: Path) -> Mapping[str, object] | None:
    map_path = root / MAP_REL_PATH
    if not map_path.is_file():
        return None
    try:
        return load_json_mapping(map_path, encoding='utf-8')
    except (OSError, ValueError):
        return None


def _report_status(
    *,
    validation_issues: tuple[str, ...],
    open_residue: tuple[Mapping[str, object], ...],
) -> str:
    if validation_issues:
        return REPORT_STATUS_INVALID
    if open_residue:
        return REPORT_STATUS_OPEN_RESIDUE
    return REPORT_STATUS_CLOSED


def _summary(
    payload: Mapping[str, object],
    *,
    surface_families: tuple[Mapping[str, object], ...],
    external_references: tuple[Mapping[str, object], ...],
    external_mechanism_coverage: tuple[dict[str, object], ...],
    residue_rows: tuple[Mapping[str, object], ...],
    validation_issues: tuple[str, ...],
) -> dict[str, object]:
    residue_counts = Counter(_string(row.get('status')) for row in residue_rows)
    maintenance_questions = _mapping_list(payload.get('maintenance_questions'))
    return {
        'surface_family_count': len(surface_families),
        'external_reference_count': len(external_references),
        'external_mechanism_facet_count': len(external_mechanism_coverage),
        'conversation_constraint_count': len(
            _mapping_list(payload.get('conversation_constraints'))
        ),
        'completeness_test_count': len(_mapping_list(payload.get('completeness_tests'))),
        'coverage_finding_count': len(_mapping_list(payload.get('coverage_findings'))),
        'maintenance_question_count': len(maintenance_questions),
        'unresolved_maintenance_question_count': sum(
            1 for row in maintenance_questions if _string(row.get('status')) == 'unresolved'
        ),
        'decided_maintenance_question_count': sum(
            1 for row in maintenance_questions if _string(row.get('status')) == 'decided'
        ),
        'deferred_maintenance_question_count': sum(
            1 for row in maintenance_questions if _string(row.get('status')) == 'deferred'
        ),
        'review_trigger_count': len(_mapping_list(payload.get('review_triggers'))),
        'feedback_loop_count': len(_mapping_list(payload.get('feedback_loops'))),
        'surface_proof_lane_ref_count': sum(
            len(_string_tuple(row.get('proof_lane_refs'))) for row in surface_families
        ),
        'residue_counts': dict(sorted(residue_counts.items())),
        'open_residue_count': int(residue_counts.get('open', 0)),
        'validation_issue_count': len(validation_issues),
    }


def _surface_projection(row: Mapping[str, object]) -> dict[str, object]:
    return {
        'id': _string(row.get('id')),
        'tao_layer': _string(row.get('tao_layer')),
        'axis': _string(row.get('axis')),
        'role': _string(row.get('role')),
        'canonical_paths': _string_tuple(row.get('canonical_paths')),
        'proof_lane_refs': _string_tuple(row.get('proof_lane_refs')),
        'must_not_own': _string_tuple(row.get('must_not_own')),
        'gap': _string(row.get('gap')),
    }


def _external_reference_projection(row: Mapping[str, object]) -> dict[str, object]:
    return {
        'id': _string(row.get('id')),
        'name': _string(row.get('name')),
        'observed_date': _string(row.get('observed_date')),
        'observed_pattern': _string(row.get('observed_pattern')),
        'repo_decision': _string(row.get('repo_decision')),
        'mechanism_facets': _string_tuple(row.get('mechanism_facets')),
        'repo_projection_refs': _string_tuple(row.get('repo_projection_refs')),
    }


def _external_mechanism_coverage(
    rows: tuple[Mapping[str, object], ...],
) -> tuple[dict[str, object], ...]:
    buckets: dict[str, dict[str, set[str]]] = {}
    for row in rows:
        reference_id = _string(row.get('id'))
        projection_refs = _string_tuple(row.get('repo_projection_refs'))
        for facet in _string_tuple(row.get('mechanism_facets')):
            bucket = buckets.setdefault(
                facet,
                {
                    'external_reference_ids': set(),
                    'repo_projection_refs': set(),
                },
            )
            if reference_id:
                bucket['external_reference_ids'].add(reference_id)
            bucket['repo_projection_refs'].update(projection_refs)
    coverage_rows: list[dict[str, object]] = []
    for facet, bucket in sorted(buckets.items()):
        coverage_rows.append(
            {
                'facet': facet,
                'external_reference_ids': tuple(sorted(bucket['external_reference_ids'])),
                'repo_projection_refs': tuple(sorted(bucket['repo_projection_refs'])),
            }
        )
    return tuple(coverage_rows)


def _conversation_constraint_projection(row: Mapping[str, object]) -> dict[str, object]:
    return {
        'id': _string(row.get('id')),
        'constraint': _string(row.get('constraint')),
        'covered_by': _string_tuple(row.get('covered_by')),
        'proof_refs': _string_tuple(row.get('proof_refs')),
    }


def _completeness_test_projection(row: Mapping[str, object]) -> dict[str, object]:
    return {
        'id': _string(row.get('id')),
        'question': _string(row.get('question')),
        'expected_answer': _string(row.get('expected_answer')),
        'proof_refs': _string_tuple(row.get('proof_refs')),
    }


def _coverage_finding_projection(row: Mapping[str, object]) -> dict[str, object]:
    return {
        'id': _string(row.get('id')),
        'finding': _string(row.get('finding')),
        'status': _string(row.get('status')),
        'proof_refs': _string_tuple(row.get('proof_refs')),
    }


def _maintenance_question_projection(row: Mapping[str, object]) -> dict[str, object]:
    projected: dict[str, object] = {
        'id': _string(row.get('id')),
        'question': _string(row.get('question')),
        'status': _string(row.get('status')),
        'owner_surface': _string(row.get('owner_surface')),
        'opened_date': _string(row.get('opened_date')),
        'review_cadence': _string(row.get('review_cadence')),
        'decision_surface': _string(row.get('decision_surface')),
        'rationale': _string(row.get('rationale')),
    }
    decision_date = _string(row.get('decision_date'))
    if decision_date:
        projected['decision_date'] = decision_date
    proof_refs = _string_tuple(row.get('proof_refs'))
    if proof_refs:
        projected['proof_refs'] = proof_refs
    revisit_trigger = _string(row.get('revisit_trigger'))
    if revisit_trigger:
        projected['revisit_trigger'] = revisit_trigger
    review_trigger_refs = _string_tuple(row.get('review_trigger_refs'))
    if review_trigger_refs:
        projected['review_trigger_refs'] = review_trigger_refs
    return projected


def _review_trigger_projection(row: Mapping[str, object]) -> dict[str, object]:
    return {
        'id': _string(row.get('id')),
        'trigger': _string(row.get('trigger')),
        'required_action': _string(row.get('required_action')),
        'owner_surface': _string(row.get('owner_surface')),
        'feedback_loop_refs': _string_tuple(row.get('feedback_loop_refs')),
        'proof_refs': _string_tuple(row.get('proof_refs')),
    }


def _feedback_loop_projection(row: Mapping[str, object]) -> dict[str, object]:
    projected: dict[str, object] = {
        'id': _string(row.get('id')),
        'intent': _string(row.get('intent')),
        'failure_signal': _string(row.get('failure_signal')),
        'implementation_response': _string(row.get('implementation_response')),
        'refactor_signal': _string(row.get('refactor_signal')),
        'proof_refs': _string_tuple(row.get('proof_refs')),
    }
    return projected


def _residue_projection(row: Mapping[str, object]) -> dict[str, object]:
    projected: dict[str, object] = {
        'id': _string(row.get('id')),
        'status': _string(row.get('status')),
        'owner_surface': _string(row.get('owner_surface')),
        'source_finding_ids': _string_tuple(row.get('source_finding_ids')),
        'summary': _string(row.get('summary')),
    }
    proof_refs = _string_tuple(row.get('proof_refs'))
    if proof_refs:
        projected['proof_refs'] = proof_refs
    next_action = _string(row.get('next_action'))
    if next_action:
        projected['next_action'] = next_action
    rationale = _string(row.get('rationale'))
    if rationale:
        projected['rationale'] = rationale
    return projected


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _mapping_list(value: object) -> tuple[Mapping[str, object], ...]:
    if not isinstance(value, list):
        return ()
    return tuple(cast('Mapping[str, object]', item) for item in value if isinstance(item, Mapping))


def _string(value: object) -> str:
    return str(value or '').strip() if isinstance(value, str) else ''


def _string_tuple(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(_string(item) for item in value if _string(item))


def _integer_or_none(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    return value if isinstance(value, int) else None
