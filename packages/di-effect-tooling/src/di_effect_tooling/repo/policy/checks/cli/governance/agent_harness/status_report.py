"""Render the agent harness status report.

Responsibility: expose the read-only agent harness status projection on the command plane.
Usage: invoke via ``di-effect repo check governance agent-harness-status``.
Boundary: CLI rendering only; report construction lives in the package-owned surface module.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from typing import Annotated

from lazy_object_proxy import Proxy

from di_effect_tooling.cli.reporting.output import emit_json_document
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.reporting.structured import emit_structured_report
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.status_report import (
    REPORT_STATUS_INVALID,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.status_report import (
    build_agent_harness_status_report,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.governance.agent-harness-status')
_AUTHORITY_FIELD_ORDER = (
    'source_text',
    'normative_authority_ref',
    'analysis_dossier',
)
_EXPLICIT_OPTIONS = {
    'json_output': ('--json',),
}

# ============================================================================
# CLI
# ============================================================================


def _build_app() -> object:
    """Build the Cyclopts app lazily so unit tests can import the runner directly."""
    app = cyclopts.App(
        name=PUBLIC_COMMAND,
        help='Render the read-only agent harness status report.',
        help_formatter='plain',
        version_flags=[],
    )

    @app.default
    def run_command(
        *,
        json_output: Annotated[
            bool,
            cyclopts.Parameter(
                name='--json',
                negative=False,
                help='Emit the status report as one JSON document.',
                show_default=False,
            ),
        ] = False,
        config_path: Annotated[
            str | None,
            cyclopts.Parameter(
                name='--config',
                help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
                show_default=False,
            ),
        ] = None,
        config_section: Annotated[
            str | None,
            cyclopts.Parameter(
                name='--config-section',
                help='TOML table path for config defaults.',
                show_default=False,
            ),
        ] = None,
        log_json: Annotated[
            bool,
            cyclopts.Parameter(
                name='--log-json',
                negative=False,
                help='Emit JSON logs.',
                show_default=False,
            ),
        ] = False,
    ) -> int:
        """Render the read-only agent harness status report."""
        args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
        return run(args)

    return app


app = Proxy(_build_app)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Render the agent harness status report from prepared args."""
    report = build_agent_harness_status_report(repo_root())
    if bool(getattr(args, 'json_output', False)):
        emit_json_document(report, sort_keys=True)
    else:
        emit_structured_report(
            'Agent Harness Status',
            _human_report_sections(report),
            report_type='agent_harness_status',
        )
    return 1 if report.get('status') == REPORT_STATUS_INVALID else 0


# ============================================================================
# Private Helpers
# ============================================================================


def _human_report_sections(report: dict[str, object]) -> tuple[dict[str, object], ...]:
    summary = mapping_or_empty(report.get('summary'))
    residue_counts = mapping_or_empty(summary.get('residue_counts'))
    sections = [
        section_payload(
            'Summary',
            rows=(
                ('Status', report.get('status')),
                ('Source map', report.get('source_map_ref')),
                ('Map schema version', report.get('map_schema_version', '')),
                ('Surfaces', summary.get('surface_family_count', 0)),
                ('External references', summary.get('external_reference_count', 0)),
                (
                    'External mechanism facets',
                    summary.get('external_mechanism_facet_count', 0),
                ),
                (
                    'Conversation constraints',
                    summary.get('conversation_constraint_count', 0),
                ),
                ('Completeness tests', summary.get('completeness_test_count', 0)),
                ('Coverage findings', summary.get('coverage_finding_count', 0)),
                ('Maintenance questions', summary.get('maintenance_question_count', 0)),
                (
                    'Unresolved questions',
                    summary.get('unresolved_maintenance_question_count', 0),
                ),
                (
                    'Decided questions',
                    summary.get('decided_maintenance_question_count', 0),
                ),
                (
                    'Deferred questions',
                    summary.get('deferred_maintenance_question_count', 0),
                ),
                ('Review triggers', summary.get('review_trigger_count', 0)),
                ('Feedback loops', summary.get('feedback_loop_count', 0)),
                ('Surface proof lane refs', summary.get('surface_proof_lane_ref_count', 0)),
                ('Residue', _format_residue_counts(residue_counts)),
                ('Validation issues', summary.get('validation_issue_count', 0)),
            ),
        )
    ]
    _append_authority_section(sections, report)
    _append_thesis_section(sections, report)
    _append_tao_chain_section(sections, report)
    surface_families = tuple(mapping_sequence(report.get('surface_families')))
    if surface_families:
        sections.append(
            section_payload('Surface boundaries', bullets=_surface_boundary_lines(surface_families))
        )
    conversation_constraints = tuple(mapping_sequence(report.get('conversation_constraints')))
    if conversation_constraints:
        sections.append(
            section_payload(
                'Conversation constraints',
                bullets=_conversation_constraint_lines(conversation_constraints),
            )
        )
    completeness_tests = tuple(mapping_sequence(report.get('completeness_tests')))
    if completeness_tests:
        sections.append(
            section_payload(
                'Completeness tests',
                bullets=_completeness_test_lines(completeness_tests),
            )
        )
    coverage_findings = tuple(mapping_sequence(report.get('coverage_findings')))
    if coverage_findings:
        sections.append(
            section_payload('Coverage findings', bullets=_coverage_finding_lines(coverage_findings))
        )
    _append_maintenance_posture_section(sections, report)
    _append_external_reference_model_section(sections, report)
    external_mechanism_coverage = tuple(mapping_sequence(report.get('external_mechanism_coverage')))
    if external_mechanism_coverage:
        sections.append(
            section_payload(
                'External mechanism coverage',
                bullets=_external_mechanism_coverage_lines(external_mechanism_coverage),
            )
        )
    review_triggers = tuple(mapping_sequence(report.get('review_triggers')))
    if review_triggers:
        sections.append(
            section_payload(
                'Review trigger actions',
                bullets=_review_trigger_lines(review_triggers),
            )
        )
    feedback_loops = tuple(mapping_sequence(report.get('feedback_loops')))
    if feedback_loops:
        sections.append(
            section_payload(
                'Feedback loop signals',
                bullets=_feedback_loop_lines(feedback_loops),
            )
        )
    _append_residue_ledger_section(sections, report)
    open_residue = tuple(mapping_sequence(report.get('open_residue')))
    if open_residue:
        sections.append(section_payload('Open residue', bullets=_open_residue_lines(open_residue)))
    issues = string_sequence(report.get('validation_issues'))
    if issues:
        sections.append(section_payload('Validation detail', bullets=issues))
    return tuple(sections)


def _append_authority_section(sections: list[dict[str, object]], report: dict[str, object]) -> None:
    authority = mapping_or_empty(report.get('authority'))
    if authority:
        sections.append(section_payload('Authority refs', bullets=_authority_lines(authority)))


def _append_thesis_section(sections: list[dict[str, object]], report: dict[str, object]) -> None:
    thesis = str(report.get('thesis') or '').strip()
    map_last_updated = str(report.get('map_last_updated') or '').strip()
    if thesis or map_last_updated:
        sections.append(
            section_payload(
                'Harness thesis',
                bullets=(f'updated={map_last_updated or "unknown"} | {thesis}',),
            )
        )


def _append_tao_chain_section(sections: list[dict[str, object]], report: dict[str, object]) -> None:
    tao_chain = string_sequence(report.get('tao_chain'))
    if tao_chain:
        sections.append(section_payload('Tao chain', bullets=(_join_values_with_arrow(tao_chain),)))


def _append_maintenance_posture_section(
    sections: list[dict[str, object]],
    report: dict[str, object],
) -> None:
    maintenance_questions = tuple(mapping_sequence(report.get('maintenance_questions')))
    if maintenance_questions:
        sections.append(
            section_payload(
                'Maintenance posture',
                bullets=_maintenance_question_lines(maintenance_questions),
            )
        )


def _append_external_reference_model_section(
    sections: list[dict[str, object]],
    report: dict[str, object],
) -> None:
    external_reference_models = tuple(mapping_sequence(report.get('external_reference_models')))
    if external_reference_models:
        sections.append(
            section_payload(
                'External reference models',
                bullets=_external_reference_model_lines(external_reference_models),
            )
        )


def _append_residue_ledger_section(
    sections: list[dict[str, object]],
    report: dict[str, object],
) -> None:
    residue_rows = tuple(mapping_sequence(report.get('residue_status')))
    if residue_rows:
        sections.append(
            section_payload('Residue ledger', bullets=_residue_ledger_lines(residue_rows))
        )


def _authority_lines(authority: dict[str, object]) -> tuple[str, ...]:
    ordered_keys = [key for key in _AUTHORITY_FIELD_ORDER if _field_text(authority, key)]
    ordered_keys.extend(sorted(key for key in authority if key not in _AUTHORITY_FIELD_ORDER))
    return tuple(f'{key}: {_field_text(authority, key)}' for key in ordered_keys)


def _surface_boundary_lines(rows: tuple[dict[str, object], ...]) -> tuple[str, ...]:
    lines: list[str] = []
    for item in rows:
        surface_id = _field_text(item, 'id')
        tao_layer = _field_text(item, 'tao_layer')
        axis = _field_text(item, 'axis')
        role = _field_text(item, 'role')
        gap = _field_text(item, 'gap')
        proof_lane_refs = _join_values(string_sequence(item.get('proof_lane_refs')))
        must_not_own = _join_values(string_sequence(item.get('must_not_own')))
        lines.append(
            f'{surface_id} [{tao_layer}/{axis}]: {role} | gap={gap} | '
            f'proof lanes: {proof_lane_refs} | must not own: {must_not_own}'
        )
    return tuple(lines)


def _maintenance_question_lines(rows: tuple[dict[str, object], ...]) -> tuple[str, ...]:
    lines: list[str] = []
    for item in rows:
        parts = [
            f'{_field_text(item, "id")} [{_field_text(item, "status")}/'
            f'{_field_text(item, "owner_surface")}]: {_field_text(item, "question")} -> '
            f'{_field_text(item, "decision_surface")}',
            f'opened={_field_text(item, "opened_date")}',
            f'cadence={_field_text(item, "review_cadence")}',
            f'rationale={_field_text(item, "rationale")}',
        ]
        decision_date = _field_text(item, 'decision_date')
        if decision_date:
            parts.append(f'decision_date={decision_date}')
        revisit_trigger = _field_text(item, 'revisit_trigger')
        if revisit_trigger:
            parts.append(f'revisit={revisit_trigger}')
        review_trigger_refs = string_sequence(item.get('review_trigger_refs'))
        if review_trigger_refs:
            parts.append(f'review triggers: {_join_values(review_trigger_refs)}')
        proof_refs = string_sequence(item.get('proof_refs'))
        if proof_refs:
            parts.append(f'proof refs: {_join_values(proof_refs)}')
        lines.append(' | '.join(parts))
    return tuple(lines)


def _external_reference_model_lines(rows: tuple[dict[str, object], ...]) -> tuple[str, ...]:
    lines: list[str] = []
    for item in rows:
        facets = _join_values(string_sequence(item.get('mechanism_facets')))
        projection_refs = _join_values(string_sequence(item.get('repo_projection_refs')))
        lines.append(
            f'{_field_text(item, "id")} ({_field_text(item, "name")}) @ '
            f'{_field_text(item, "observed_date")}: '
            f'{_field_text(item, "observed_pattern")} -> {_field_text(item, "repo_decision")} | '
            f'facets: {facets} | refs: {projection_refs}'
        )
    return tuple(lines)


def _conversation_constraint_lines(rows: tuple[dict[str, object], ...]) -> tuple[str, ...]:
    lines: list[str] = []
    for item in rows:
        covered_by = _join_values(string_sequence(item.get('covered_by')))
        parts = [f'{_field_text(item, "id")}: {_field_text(item, "constraint")} [{covered_by}]']
        proof_refs = string_sequence(item.get('proof_refs'))
        if proof_refs:
            parts.append(f'proof refs: {_join_values(proof_refs)}')
        lines.append(' | '.join(parts))
    return tuple(lines)


def _completeness_test_lines(rows: tuple[dict[str, object], ...]) -> tuple[str, ...]:
    lines: list[str] = []
    for item in rows:
        parts = [
            f'{_field_text(item, "id")}: {_field_text(item, "question")} -> '
            f'{_field_text(item, "expected_answer")}'
        ]
        proof_refs = string_sequence(item.get('proof_refs'))
        if proof_refs:
            parts.append(f'proof refs: {_join_values(proof_refs)}')
        lines.append(' | '.join(parts))
    return tuple(lines)


def _coverage_finding_lines(rows: tuple[dict[str, object], ...]) -> tuple[str, ...]:
    lines: list[str] = []
    for item in rows:
        parts = [
            f'{_field_text(item, "id")} [{_field_text(item, "status")}]: '
            f'{_field_text(item, "finding")}'
        ]
        proof_refs = string_sequence(item.get('proof_refs'))
        if proof_refs:
            parts.append(f'proof refs: {_join_values(proof_refs)}')
        lines.append(' | '.join(parts))
    return tuple(lines)


def _external_mechanism_coverage_lines(
    rows: tuple[dict[str, object], ...],
) -> tuple[str, ...]:
    lines: list[str] = []
    for item in rows:
        facet = _field_text(item, 'facet')
        reference_ids = _join_values(string_sequence(item.get('external_reference_ids')))
        projection_refs = _join_values(string_sequence(item.get('repo_projection_refs')))
        lines.append(f'{facet} [{reference_ids}]: {projection_refs}')
    return tuple(lines)


def _review_trigger_lines(rows: tuple[dict[str, object], ...]) -> tuple[str, ...]:
    lines: list[str] = []
    for item in rows:
        parts = [
            f'{_field_text(item, "id")}: {_field_text(item, "trigger")} -> '
            f'{_field_text(item, "required_action")}'
        ]
        owner_surface = _field_text(item, 'owner_surface')
        if owner_surface:
            parts.append(f'owner={owner_surface}')
        feedback_loop_refs = string_sequence(item.get('feedback_loop_refs'))
        if feedback_loop_refs:
            parts.append(f'feedback loops: {_join_values(feedback_loop_refs)}')
        proof_refs = string_sequence(item.get('proof_refs'))
        if proof_refs:
            parts.append(f'proof refs: {_join_values(proof_refs)}')
        lines.append(' | '.join(parts))
    return tuple(lines)


def _feedback_loop_lines(rows: tuple[dict[str, object], ...]) -> tuple[str, ...]:
    lines: list[str] = [
        f'{_field_text(item, "id")}: {_field_text(item, "failure_signal")} -> '
        f'{_field_text(item, "implementation_response")}'
        for item in rows
    ]
    return tuple(lines)


def _residue_ledger_lines(rows: tuple[dict[str, object], ...]) -> tuple[str, ...]:
    lines: list[str] = []
    for item in rows:
        parts = [
            f'{_field_text(item, "id")} [{_field_text(item, "status")}/'
            f'{_field_text(item, "owner_surface")}]: {_field_text(item, "summary")}',
            f'findings: {_join_values(string_sequence(item.get("source_finding_ids")))}',
        ]
        proof_refs = string_sequence(item.get('proof_refs'))
        if proof_refs:
            parts.append(f'proof refs: {_join_values(proof_refs)}')
        next_action = _field_text(item, 'next_action')
        if next_action:
            parts.append(f'next action: {next_action}')
        rationale = _field_text(item, 'rationale')
        if rationale:
            parts.append(f'rationale: {rationale}')
        lines.append(' | '.join(parts))
    return tuple(lines)


def _open_residue_lines(open_residue: tuple[dict[str, object], ...]) -> tuple[str, ...]:
    lines: list[str] = []
    for item in open_residue:
        next_action = _field_text(item, 'next_action')
        owner = _field_text(item, 'owner_surface')
        lines.append(f'{item.get("id")} [{owner}]: {next_action}')
    return tuple(lines)


def _format_residue_counts(residue_counts: dict[str, object]) -> str:
    if not residue_counts:
        return 'none'
    return ', '.join(f'{key}={residue_counts[key]}' for key in sorted(residue_counts))


def _join_values(values: Sequence[str]) -> str:
    return ', '.join(values) if values else 'none'


def _join_values_with_arrow(values: Sequence[str]) -> str:
    return ' -> '.join(values) if values else 'none'


def _field_text(item: dict[str, object], field: str) -> str:
    return str(item.get(field) or '').strip()


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
