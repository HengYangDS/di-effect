"""Skill evaluation contract reporting.

Responsibility: summarize tracked ``skills/<skill>/eval.yaml`` contracts as static artifacts.
Usage: called by the skill-eval CLI command.
Boundary: validates local references and command-plane registration; does not execute prompts.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.opportunity.skill_eval.case_validation import STATUS_FAIL
from di_effect_tooling.repo.opportunity.skill_eval.case_validation import STATUS_OK
from di_effect_tooling.repo.opportunity.skill_eval.case_validation import STATUS_WARN
from di_effect_tooling.repo.opportunity.skill_eval.case_validation import case_result
from di_effect_tooling.repo.opportunity.skill_eval.case_validation import evaluate_case
from di_effect_tooling.repo.opportunity.skill_eval.case_validation import finding as build_finding
from di_effect_tooling.repo.opportunity.skill_eval.contract import EVAL_VERSION
from di_effect_tooling.repo.opportunity.skill_eval.contract import escape_markdown_table_cell
from di_effect_tooling.repo.opportunity.skill_eval.contract import eval_is_sequence
from di_effect_tooling.repo.opportunity.skill_eval.contract import missing_eval_required_case_kinds
from di_effect_tooling.repo.opportunity.skill_eval.contract import parse_yaml_mapping
from di_effect_tooling.repo.opportunity.skill_eval.contract import repo_relative_path
from di_effect_tooling.repo.opportunity.skill_eval.contract import resolve_repo_relative_path
from di_effect_tooling.repo.opportunity.skill_eval.coverage import build_skill_eval_coverage
from di_effect_tooling.repo.opportunity.skill_eval.coverage import known_skill_names
from di_effect_tooling.repo.opportunity.skill_eval.coverage import (
    load_skill_activation_contract_rows,
)
from di_effect_tooling.repo.opportunity.skill_eval.coverage import summarize_skill_eval_coverage
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import POLICY_PATH
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import collect_contract_report
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def build_skill_eval_report(*, root: Path, skills_root: Path) -> dict[str, object]:
    """Build a deterministic static skill-evaluation report."""
    resolved_root = resolve_repo_relative_path(root, skills_root)
    contract_rows = load_skill_activation_contract_rows(root)
    skill_names = known_skill_names(
        root=root,
        skills_root=resolved_root,
        rows=contract_rows,
    )
    coverage_rows, coverage_findings = build_skill_eval_coverage(
        root=root,
        skills_root=resolved_root,
        contract_rows=contract_rows,
    )
    results: list[dict[str, object]] = []
    findings: list[dict[str, object]] = []
    contract_count = 0
    for skill_dir in sorted(path for path in resolved_root.iterdir() if path.is_dir()):
        eval_path = skill_dir / 'eval.yaml'
        if not eval_path.is_file():
            continue
        contract_count += 1
        skill_results, skill_findings = _evaluate_skill_eval_contract(
            root=root,
            skill_name=skill_dir.name,
            eval_path=eval_path,
            known_skill_names=skill_names,
        )
        results.extend(skill_results)
        findings.extend(skill_findings)
    findings.extend(coverage_findings)
    findings.extend(_activation_contract_findings(root))
    summary = _summary(
        contract_count=contract_count,
        results=results,
        findings=findings,
        coverage_rows=coverage_rows,
    )
    return {
        'version': 1,
        'skills_root': repo_relative_path(root, resolved_root),
        'summary': summary,
        'results': results,
        'coverage': coverage_rows,
        'findings': findings,
    }


def render_skill_eval_markdown(payload: Mapping[str, object]) -> str:
    """Render a skill-evaluation report as Markdown."""
    summary = mapping_or_empty(payload.get('summary'))
    results = payload.get('results')
    result_rows = results if isinstance(results, list) else []
    coverage = payload.get('coverage')
    coverage_rows = coverage if isinstance(coverage, list) else []
    lines = [
        '# Skill Evaluation Report',
        '',
        '- Contracts: {}'.format(summary.get('contract_count', 0)),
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
        '- Primary-owner conflicts: {}'.format(summary.get('primary_owner_conflict_count', 0)),
        '- Retired-name residue: {}'.format(summary.get('retired_name_residue_count', 0)),
        '',
        '| Skill | Case | Kind | Status | Findings |',
        '| --- | --- | --- | --- | --- |',
    ]
    if not result_rows:
        lines.append('| _none_ | _none_ | _none_ | pass | _no eval contracts_ |')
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
    return '\n'.join(lines) + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _evaluate_skill_eval_contract(
    *,
    root: Path,
    skill_name: str,
    eval_path: Path,
    known_skill_names: frozenset[str],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    eval_rel = repo_relative_path(root, eval_path)
    payload = parse_yaml_mapping(eval_path)
    eval_payload = payload.get('eval')
    if not isinstance(eval_payload, MappingABC):
        finding = build_finding(
            skill=skill_name,
            case_id='',
            status=STATUS_FAIL,
            check='eval_missing_root',
            message=f'{eval_rel} must contain an eval mapping',
            evidence=eval_rel,
        )
        return [], [finding]
    contract_findings = _contract_findings(
        skill_name=skill_name,
        eval_rel=eval_rel,
        eval_payload=eval_payload,
    )
    case_results: list[dict[str, object]] = []
    case_findings: list[dict[str, object]] = []
    cases = eval_payload.get('cases')
    if not eval_is_sequence(cases):
        return [], [
            *contract_findings,
            build_finding(
                skill=skill_name,
                case_id='',
                status=STATUS_FAIL,
                check='eval_missing_cases',
                message=f'{eval_rel} eval.cases must be a non-empty sequence',
                evidence=eval_rel,
            ),
        ]
    if len(cases) == 0:
        return [], [
            *contract_findings,
            build_finding(
                skill=skill_name,
                case_id='',
                status=STATUS_FAIL,
                check='eval_missing_cases',
                message=f'{eval_rel} eval.cases must be a non-empty sequence',
                evidence=eval_rel,
            ),
        ]
    missing_required_kinds = missing_eval_required_case_kinds(cases)
    if missing_required_kinds:
        contract_findings.append(
            build_finding(
                skill=skill_name,
                case_id='',
                status=STATUS_FAIL,
                check='eval_missing_required_case_kind',
                message='eval.cases must include required kind(s): '
                f'{", ".join(missing_required_kinds)}',
                evidence=eval_rel,
            )
        )
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, MappingABC):
            finding = build_finding(
                skill=skill_name,
                case_id=f'case-{index}',
                status=STATUS_FAIL,
                check='eval_case_invalid',
                message=f'{eval_rel} eval.cases[{index}] must be a mapping',
                evidence=eval_rel,
            )
            case_results.append(case_result(skill_name, f'case-{index}', '', '', [finding]))
            case_findings.append(finding)
            continue
        findings = evaluate_case(
            root=root,
            skill_name=skill_name,
            eval_rel=eval_rel,
            index=index,
            case=case,
            known_skill_names=known_skill_names,
        )
        case_id = str(case.get('id') or f'case-{index}').strip()
        case_results.append(
            case_result(
                skill_name,
                case_id,
                str(case.get('kind') or '').strip(),
                str(case.get('prompt') or '').strip(),
                findings,
            )
        )
        case_findings.extend(findings)
    return case_results, [*contract_findings, *case_findings]


def _contract_findings(
    *,
    skill_name: str,
    eval_rel: str,
    eval_payload: Mapping[object, object],
) -> list[dict[str, object]]:
    findings = []
    if eval_payload.get('version') != EVAL_VERSION:
        findings.append(
            build_finding(
                skill=skill_name,
                case_id='',
                status=STATUS_FAIL,
                check='eval_version_mismatch',
                message=f'{eval_rel} eval.version must be {EVAL_VERSION}',
                evidence=eval_rel,
            )
        )
    declared_skill = str(eval_payload.get('skill') or '').strip()
    if declared_skill != skill_name:
        findings.append(
            build_finding(
                skill=skill_name,
                case_id='',
                status=STATUS_FAIL,
                check='eval_skill_mismatch',
                message=f'{eval_rel} eval.skill must be {skill_name!r}',
                evidence=eval_rel,
            )
        )
    return findings


def _summary(
    *,
    contract_count: int,
    results: Sequence[Mapping[str, object]],
    findings: Sequence[Mapping[str, object]],
    coverage_rows: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    failing_findings = sum(1 for row in findings if row.get('status') == STATUS_FAIL)
    warning_findings = sum(1 for row in findings if row.get('status') == STATUS_WARN)
    return {
        'contract_count': contract_count,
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
        **summarize_skill_eval_coverage(coverage_rows),
    }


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
