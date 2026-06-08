"""Skill proof reporting.

Responsibility: summarize tracked skill proofs as static artifacts.
Usage: called by the skill-proof CLI command.
Boundary: validates local references and command-plane registration; does not execute prompts.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_tooling.repo.opportunity.skill_proof.case_validation import STATUS_FAIL
from di_effect_tooling.repo.opportunity.skill_proof.case_validation import STATUS_OK
from di_effect_tooling.repo.opportunity.skill_proof.case_validation import STATUS_WARN
from di_effect_tooling.repo.opportunity.skill_proof.case_validation import case_result
from di_effect_tooling.repo.opportunity.skill_proof.case_validation import evaluate_case
from di_effect_tooling.repo.opportunity.skill_proof.case_validation import finding as build_finding
from di_effect_tooling.repo.opportunity.skill_proof.contract import PROOF_VERSION
from di_effect_tooling.repo.opportunity.skill_proof.contract import escape_markdown_table_cell
from di_effect_tooling.repo.opportunity.skill_proof.contract import (
    missing_proof_required_case_kinds,
)
from di_effect_tooling.repo.opportunity.skill_proof.contract import proof_is_sequence
from di_effect_tooling.repo.opportunity.skill_proof.contract import repo_relative_path
from di_effect_tooling.repo.opportunity.skill_proof.contract import resolve_repo_relative_path
from di_effect_tooling.repo.opportunity.skill_proof.coverage import build_skill_proof_coverage
from di_effect_tooling.repo.opportunity.skill_proof.coverage import known_skill_names
from di_effect_tooling.repo.opportunity.skill_proof.coverage import (
    load_skill_activation_contract_rows,
)
from di_effect_tooling.repo.opportunity.skill_proof.coverage import summarize_skill_proof_coverage
from di_effect_tooling.repo.opportunity.skill_proof.proofs import SKILL_PROOFS_PATH
from di_effect_tooling.repo.opportunity.skill_proof.proofs import skill_proof_payload
from di_effect_tooling.repo.opportunity.skill_proof.proofs import skill_proof_suite
from di_effect_tooling.repo.opportunity.skill_proof.relation_coverage import (
    build_skill_relation_proof_coverage,
)
from di_effect_tooling.repo.opportunity.skill_proof.relation_coverage import (
    summarize_skill_relation_proof_coverage,
)
from di_effect_tooling.repo.opportunity.skill_proof.validation.command_coverage import (
    command_path_label,
)
from di_effect_tooling.repo.opportunity.skill_proof.validation.command_coverage import (
    missing_closure_validation_command_paths,
)
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import POLICY_PATH
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import collect_contract_report
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def build_skill_proof_report(*, root: Path, skills_root: Path) -> dict[str, object]:
    """Build a deterministic static skill proof report."""
    resolved_root = resolve_repo_relative_path(root, skills_root)
    contract_rows = load_skill_activation_contract_rows(root)
    skill_names = known_skill_names(
        root=root,
        skills_root=resolved_root,
        rows=contract_rows,
    )
    coverage_rows, coverage_findings = build_skill_proof_coverage(
        root=root,
        skills_root=resolved_root,
        contract_rows=contract_rows,
    )
    relation_rows, relation_findings = build_skill_relation_proof_coverage(
        root=root,
        contract_rows=contract_rows,
        known_skill_names=skill_names,
    )
    contract_index = {
        str(row['name']): row for row in contract_rows if isinstance(row.get('name'), str)
    }
    results: list[dict[str, object]] = []
    findings: list[dict[str, object]] = []
    suite_count = 0
    proof_payload = skill_proof_payload(root)
    if proof_payload and proof_payload.get('version') != PROOF_VERSION:
        findings.append(
            build_finding(
                skill='skill-proofs',
                case_id='',
                status=STATUS_FAIL,
                check='proof_version_mismatch',
                message=f'{SKILL_PROOFS_PATH.as_posix()} version must be {PROOF_VERSION}',
                evidence=SKILL_PROOFS_PATH.as_posix(),
            )
        )
    for skill_dir in sorted(path for path in resolved_root.iterdir() if path.is_dir()):
        suite = skill_proof_suite(root=root, skill_name=skill_dir.name)
        if suite is None:
            continue
        suite_count += 1
        skill_results, skill_findings = _evaluate_skill_proof_suite(
            root=root,
            skill_name=skill_dir.name,
            suite=suite,
            known_skill_names=skill_names,
        )
        results.extend(skill_results)
        findings.extend(skill_findings)
        findings.extend(
            _post_check_command_findings(
                skill_name=skill_dir.name,
                suite=suite,
                contract=contract_index.get(skill_dir.name),
            )
        )
    findings.extend(coverage_findings)
    findings.extend(relation_findings)
    findings.extend(_activation_contract_findings(root))
    summary = _summary(
        suite_count=suite_count,
        results=results,
        findings=findings,
        coverage_rows=coverage_rows,
        relation_rows=relation_rows,
    )
    return {
        'version': 1,
        'skills_root': repo_relative_path(root, resolved_root),
        'summary': summary,
        'results': results,
        'coverage': coverage_rows,
        'relation_coverage': relation_rows,
        'findings': findings,
    }


def render_skill_proof_markdown(payload: Mapping[str, object]) -> str:
    """Render a skill proof report as Markdown."""
    summary = mapping_or_empty(payload.get('summary'))
    results = payload.get('results')
    result_rows = results if isinstance(results, list) else []
    coverage = payload.get('coverage')
    coverage_rows = coverage if isinstance(coverage, list) else []
    relation_coverage = payload.get('relation_coverage')
    relation_rows = relation_coverage if isinstance(relation_coverage, list) else []
    lines = [
        '# Skill Proof Report',
        '',
        '- Proof suites: {}'.format(summary.get('suite_count', 0)),
        '- Skills: {}'.format(summary.get('skill_count', 0)),
        '- Covered skills: {}'.format(summary.get('covered_skill_count', 0)),
        '- Coverage recommendations: {}'.format(summary.get('coverage_recommended_count', 0)),
        '- Cases: {}'.format(summary.get('case_count', 0)),
        '- Passing cases: {}'.format(summary.get('pass', 0)),
        '- Warning cases: {}'.format(summary.get('warn', 0)),
        '- Failing cases: {}'.format(summary.get('fail', 0)),
        '- Failing findings: {}'.format(summary.get('failing_finding_count', 0)),
        '- Warning findings: {}'.format(summary.get('warning_finding_count', 0)),
        '- Composition cases: {}'.format(summary.get('composition_case_count', 0)),
        '- Passing composition cases: {}'.format(summary.get('composition_case_pass_count', 0)),
        '- Conflict-resolution cases: {}'.format(summary.get('conflict_resolution_case_count', 0)),
        '- Declared skill relations: {}'.format(summary.get('relation_count', 0)),
        '- Covered skill relations: {}'.format(summary.get('relation_covered_count', 0)),
        '- Required relation gaps: {}'.format(summary.get('required_relation_uncovered_count', 0)),
        '- Recommended relation gaps: {}'.format(
            summary.get('recommended_relation_uncovered_count', 0)
        ),
        '- Primary-authority conflicts: {}'.format(summary.get('primary_owner_conflict_count', 0)),
        '- Retired-name residue: {}'.format(summary.get('retired_name_residue_count', 0)),
        '',
        '| Skill | Case | Kind | Status | Findings |',
        '| --- | --- | --- | --- | --- |',
    ]
    if not result_rows:
        lines.append('| _none_ | _none_ | _none_ | pass | _no proof suites_ |')
    for row in result_rows:
        if not isinstance(row, MappingABC):
            continue
        row_mapping = mapping_or_empty(row)
        lines.append(
            '| `{}` | `{}` | {} | {} | {} |'.format(
                escape_markdown_table_cell(row_mapping.get('skill')),
                escape_markdown_table_cell(row_mapping.get('case_id')),
                escape_markdown_table_cell(row_mapping.get('kind')),
                escape_markdown_table_cell(row_mapping.get('status')),
                escape_markdown_table_cell(row_mapping.get('finding_count')),
            )
        )
    lines.extend(
        (
            '',
            '## Coverage',
            '',
            '| Skill | Status | Required Reasons | Recommended Reasons | Evidence |',
            '| --- | --- | --- | --- | --- |',
        )
    )
    if not coverage_rows:
        lines.append('| _none_ | optional | _none_ | _none_ | _no tracked skills_ |')
    for row in coverage_rows:
        if not isinstance(row, MappingABC):
            continue
        row_mapping = mapping_or_empty(row)
        lines.append(
            '| `{}` | {} | {} | {} | {} |'.format(
                escape_markdown_table_cell(row_mapping.get('skill')),
                escape_markdown_table_cell(row_mapping.get('status')),
                _join_cell(row_mapping.get('required_reasons')),
                _join_cell(row_mapping.get('recommended_reasons')),
                escape_markdown_table_cell(row_mapping.get('evidence')),
            )
        )
    lines.extend(
        (
            '',
            '## Relation Coverage',
            '',
            '| Relation | Source Skill | Target Skill | Status | Priority | Reasons | Proof Cases |',
            '| --- | --- | --- | --- | --- | --- | --- |',
        )
    )
    if not relation_rows:
        lines.append(
            '| _none_ | _none_ | _none_ | covered | optional | _none_ | _no declared relations_ |'
        )
    for row in relation_rows:
        if not isinstance(row, MappingABC):
            continue
        row_mapping = mapping_or_empty(row)
        lines.append(
            '| {} | `{}` | `{}` | {} | {} | {} | {} |'.format(
                escape_markdown_table_cell(row_mapping.get('relation')),
                escape_markdown_table_cell(row_mapping.get('source_skill')),
                escape_markdown_table_cell(row_mapping.get('target_skill')),
                escape_markdown_table_cell(row_mapping.get('status')),
                escape_markdown_table_cell(row_mapping.get('proof_priority')),
                _join_cell(row_mapping.get('recommendation_reasons')),
                _join_cell(row_mapping.get('proof_cases')),
            )
        )
    return '\n'.join(lines) + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _evaluate_skill_proof_suite(
    *,
    root: Path,
    skill_name: str,
    suite: Mapping[str, object],
    known_skill_names: frozenset[str],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    proof_rel = SKILL_PROOFS_PATH.as_posix()
    suite_findings: list[dict[str, object]] = []
    case_results: list[dict[str, object]] = []
    case_findings: list[dict[str, object]] = []
    cases = suite.get('cases')
    if not proof_is_sequence(cases):
        return [], [
            *suite_findings,
            build_finding(
                skill=skill_name,
                case_id='',
                status=STATUS_FAIL,
                check='proof_missing_cases',
                message=f'{proof_rel} proof suite cases must be a non-empty sequence',
                evidence=proof_rel,
            ),
        ]
    case_sequence = cast('Sequence[object]', cases)
    if len(case_sequence) == 0:
        return [], [
            *suite_findings,
            build_finding(
                skill=skill_name,
                case_id='',
                status=STATUS_FAIL,
                check='proof_missing_cases',
                message=f'{proof_rel} proof suite cases must be a non-empty sequence',
                evidence=proof_rel,
            ),
        ]
    missing_required_kinds = missing_proof_required_case_kinds(case_sequence)
    if missing_required_kinds:
        suite_findings.append(
            build_finding(
                skill=skill_name,
                case_id='',
                status=STATUS_FAIL,
                check='proof_missing_required_case_kind',
                message='proof suite cases must include required kind(s): '
                f'{", ".join(missing_required_kinds)}',
                evidence=proof_rel,
            )
        )
    for index, case in enumerate(case_sequence, start=1):
        if not isinstance(case, MappingABC):
            finding = build_finding(
                skill=skill_name,
                case_id=f'case-{index}',
                status=STATUS_FAIL,
                check='proof_case_invalid',
                message=f'{proof_rel} proof suite cases[{index}] must be a mapping',
                evidence=proof_rel,
            )
            case_results.append(case_result(skill_name, f'case-{index}', '', '', [finding]))
            case_findings.append(finding)
            continue
        case_mapping = mapping_or_empty(case)
        findings = evaluate_case(
            root=root,
            skill_name=skill_name,
            proof_rel=proof_rel,
            index=index,
            case=cast('Mapping[object, object]', case_mapping),
            known_skill_names=known_skill_names,
        )
        case_id = str(case_mapping.get('id') or f'case-{index}').strip()
        case_results.append(
            case_result(
                skill_name,
                case_id,
                str(case_mapping.get('kind') or '').strip(),
                str(case_mapping.get('prompt') or '').strip(),
                findings,
            )
        )
        case_findings.extend(findings)
    return case_results, [*suite_findings, *case_findings]


def _summary(
    *,
    suite_count: int,
    results: Sequence[Mapping[str, object]],
    findings: Sequence[Mapping[str, object]],
    coverage_rows: Sequence[Mapping[str, object]],
    relation_rows: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    failing_findings = sum(1 for row in findings if row.get('status') == STATUS_FAIL)
    warning_findings = sum(1 for row in findings if row.get('status') == STATUS_WARN)
    return {
        'suite_count': suite_count,
        'case_count': len(results),
        'pass': sum(1 for row in results if row.get('status') == STATUS_OK),
        'warn': sum(1 for row in results if row.get('status') == STATUS_WARN),
        'fail': sum(1 for row in results if row.get('status') == STATUS_FAIL),
        'finding_count': len(findings),
        'failing_finding_count': failing_findings,
        'warning_finding_count': warning_findings,
        'composition_case_count': sum(
            1 for row in results if row.get('kind') == 'composition_activation'
        ),
        'composition_case_pass_count': sum(
            1
            for row in results
            if row.get('kind') == 'composition_activation' and row.get('status') == STATUS_OK
        ),
        'conflict_resolution_case_count': sum(
            1 for row in results if row.get('kind') == 'conflict_resolution'
        ),
        'primary_owner_conflict_count': sum(
            1
            for row in findings
            if row.get('check') == 'subject_contract'
            and 'multiple primary skill owners' in str(row.get('message') or '')
        ),
        'retired_name_residue_count': sum(
            1 for row in findings if row.get('check') == 'retired_skill_name_residue'
        ),
        **summarize_skill_proof_coverage(coverage_rows),
        **summarize_skill_relation_proof_coverage(relation_rows),
    }


def _post_check_command_findings(
    *,
    skill_name: str,
    suite: Mapping[str, object],
    contract: Mapping[str, object] | None,
) -> list[dict[str, object]]:
    if contract is None:
        return []
    findings = []
    for command_path in missing_closure_validation_command_paths(contract=contract, suite=suite):
        command_label = command_path_label(command_path)
        findings.append(
            build_finding(
                skill=skill_name,
                case_id='',
                status=STATUS_FAIL,
                check='proof_missing_post_check_command',
                message='closure_validation cases must cover activation post_check command: '
                f'{command_label}',
                evidence=f'{SKILL_PROOFS_PATH.as_posix()} + {POLICY_PATH.as_posix()}',
            )
        )
    return findings


def _activation_contract_findings(root: Path) -> list[dict[str, object]]:
    if not (root / POLICY_PATH).is_file():
        return []
    report = collect_contract_report(root, enforce_repo_closure=False)
    findings = []
    for entry in report.issues:
        if not str(entry.code).startswith('skill_activation_contract.'):
            continue
        findings.append(
            build_finding(
                skill='activation-contract',
                case_id='',
                status=STATUS_FAIL,
                check=str(entry.key),
                message=entry.message,
                evidence=POLICY_PATH.as_posix(),
            )
        )
    return findings


def _join_cell(value: object) -> str:
    if not isinstance(value, list):
        return ''
    return escape_markdown_table_cell(', '.join(str(item) for item in value if str(item).strip()))
