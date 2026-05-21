"""Skill evaluation contract reporting.

Responsibility: summarize tracked ``skills/<skill>/eval.yaml`` contracts as static artifacts.
Usage: called by the skill-eval CLI command.
Boundary: validates local references and command-plane registration; does not execute prompts.
"""

# ============================================================================
# Imports
# ============================================================================

import re
import shlex
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.opportunity.skill_eval.contract import EVAL_CASE_KINDS
from di_effect_tooling.repo.opportunity.skill_eval.contract import EVAL_VERSION
from di_effect_tooling.repo.opportunity.skill_eval.contract import escape_markdown_table_cell
from di_effect_tooling.repo.opportunity.skill_eval.contract import eval_is_sequence
from di_effect_tooling.repo.opportunity.skill_eval.contract import eval_string_sequence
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
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_prefix,
)
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

STATUS_FAIL = 'fail'
STATUS_OK = 'pass'
STATUS_WARN = 'warn'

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
        finding = _finding(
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
            _finding(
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
            _finding(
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
            _finding(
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
            finding = _finding(
                skill=skill_name,
                case_id=f'case-{index}',
                status=STATUS_FAIL,
                check='eval_case_invalid',
                message=f'{eval_rel} eval.cases[{index}] must be a mapping',
                evidence=eval_rel,
            )
            case_results.append(_case_result(skill_name, f'case-{index}', '', '', [finding]))
            case_findings.append(finding)
            continue
        findings = _evaluate_case(
            root=root,
            skill_name=skill_name,
            eval_rel=eval_rel,
            index=index,
            case=case,
            known_skill_names=known_skill_names,
        )
        case_id = str(case.get('id') or f'case-{index}').strip()
        case_results.append(
            _case_result(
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
            _finding(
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
            _finding(
                skill=skill_name,
                case_id='',
                status=STATUS_FAIL,
                check='eval_skill_mismatch',
                message=f'{eval_rel} eval.skill must be {skill_name!r}',
                evidence=eval_rel,
            )
        )
    return findings


def _evaluate_case(
    *,
    root: Path,
    skill_name: str,
    eval_rel: str,
    index: int,
    case: Mapping[object, object],
    known_skill_names: frozenset[str],
) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    case_id = str(case.get('id') or f'case-{index}').strip()
    prompt = str(case.get('prompt') or '').strip()
    if not str(case.get('id') or '').strip():
        findings.append(
            _case_finding(skill_name, case_id, 'eval_case_missing_id', 'case id is required')
        )
    if not prompt:
        findings.append(
            _case_finding(skill_name, case_id, 'eval_case_missing_prompt', 'prompt is required')
        )
    kind = str(case.get('kind') or '').strip()
    expected_skills = eval_string_sequence(case.get('expected_skills'))
    forbidden_skills = eval_string_sequence(case.get('forbidden_skills'))
    validation_commands = eval_string_sequence(case.get('validation_commands'))
    if kind not in EVAL_CASE_KINDS:
        findings.append(
            _case_finding(
                skill_name,
                case_id,
                'eval_case_kind_invalid',
                f'kind must be one of {sorted(EVAL_CASE_KINDS)!r}',
            )
        )
        return findings
    findings.extend(
        _case_expectation_findings(
            skill_name=skill_name,
            case_id=case_id,
            kind=kind,
            expected_skills=expected_skills,
            forbidden_skills=forbidden_skills,
            validation_commands=validation_commands,
        )
    )
    findings.extend(
        _unknown_skill_findings(
            skill_name=skill_name,
            case_id=case_id,
            field='expected_skills',
            skills=expected_skills,
            known_skill_names=known_skill_names,
        )
    )
    findings.extend(
        _unknown_skill_findings(
            skill_name=skill_name,
            case_id=case_id,
            field='forbidden_skills',
            skills=forbidden_skills,
            known_skill_names=known_skill_names,
        )
    )
    findings.extend(
        _pre_read_findings(
            root=root,
            skill_name=skill_name,
            case_id=case_id,
            paths=eval_string_sequence(case.get('expected_pre_reads')),
        )
    )
    findings.extend(
        _validation_command_findings(
            skill_name=skill_name,
            case_id=case_id,
            commands=validation_commands,
        )
    )
    if not eval_string_sequence(case.get('acceptance')):
        findings.append(
            _case_finding(
                skill_name,
                case_id,
                'eval_case_missing_acceptance',
                'acceptance statements are recommended for durable eval evidence',
                status=STATUS_WARN,
            )
        )
    for finding in findings:
        finding['evidence'] = eval_rel
    return findings


def _case_expectation_findings(
    *,
    skill_name: str,
    case_id: str,
    kind: str,
    expected_skills: Sequence[str],
    forbidden_skills: Sequence[str],
    validation_commands: Sequence[str],
) -> list[dict[str, object]]:
    findings = []
    if kind == 'positive_activation' and skill_name not in expected_skills:
        findings.append(
            _case_finding(
                skill_name,
                case_id,
                'eval_case_missing_expected_skill',
                f'positive_activation must expect {skill_name!r}',
            )
        )
    if kind == 'negative_activation' and skill_name not in forbidden_skills:
        findings.append(
            _case_finding(
                skill_name,
                case_id,
                'eval_case_missing_forbidden_skill',
                f'negative_activation must forbid {skill_name!r}',
            )
        )
    if kind == 'boundary_activation' and not (expected_skills or forbidden_skills):
        findings.append(
            _case_finding(
                skill_name,
                case_id,
                'eval_case_missing_expectation',
                'boundary_activation must name expected_skills or forbidden_skills',
            )
        )
    if kind == 'closure_validation' and not validation_commands:
        findings.append(
            _case_finding(
                skill_name,
                case_id,
                'eval_case_missing_validation',
                'closure_validation must name validation_commands',
            )
        )
    return findings


def _unknown_skill_findings(
    *,
    skill_name: str,
    case_id: str,
    field: str,
    skills: Sequence[str],
    known_skill_names: frozenset[str],
) -> list[dict[str, object]]:
    findings = []
    for referenced_skill in skills:
        if referenced_skill in known_skill_names:
            continue
        findings.append(
            _case_finding(
                skill_name,
                case_id,
                'eval_case_unknown_skill',
                f'{field} references unknown skill {referenced_skill!r}',
            )
        )
    return findings


def _pre_read_findings(
    *,
    root: Path,
    skill_name: str,
    case_id: str,
    paths: Sequence[str],
) -> list[dict[str, object]]:
    findings = []
    for rel_path in paths:
        if resolve_repo_relative_path(root, Path(rel_path)).is_file():
            continue
        findings.append(
            _case_finding(
                skill_name,
                case_id,
                'eval_case_missing_pre_read',
                f'expected_pre_reads path does not exist: {rel_path}',
            )
        )
    return findings


def _validation_command_findings(
    *,
    skill_name: str,
    case_id: str,
    commands: Sequence[str],
) -> list[dict[str, object]]:
    findings = []
    for command in commands:
        tokens = _command_plane_tokens(command)
        if tokens and resolve_command_plane_command_spec_prefix(tokens) is not None:
            continue
        findings.append(
            _case_finding(
                skill_name,
                case_id,
                'eval_case_command_unresolved',
                f'validation command is not a registered di-effect command: {command}',
            )
        )
    return findings


def _case_result(
    skill: str,
    case_id: str,
    kind: str,
    prompt: str,
    findings: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    status = STATUS_OK
    if any(finding.get('status') == STATUS_FAIL for finding in findings):
        status = STATUS_FAIL
    elif any(finding.get('status') == STATUS_WARN for finding in findings):
        status = STATUS_WARN
    return {
        'skill': skill,
        'case_id': case_id,
        'kind': kind,
        'status': status,
        'prompt': prompt,
        'finding_count': len(findings),
    }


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
        **summarize_skill_eval_coverage(coverage_rows),
    }


def _case_finding(
    skill: str,
    case_id: str,
    check: str,
    message: str,
    *,
    status: str = STATUS_FAIL,
) -> dict[str, object]:
    return _finding(
        skill=skill,
        case_id=case_id,
        status=status,
        check=check,
        message=message,
        evidence='',
    )


def _finding(
    *,
    skill: str,
    case_id: str,
    status: str,
    check: str,
    message: str,
    evidence: str,
) -> dict[str, object]:
    finding_parts = (skill, case_id, check) if case_id else (skill, check)
    finding_id = re.sub(r'[^A-Za-z0-9_.:-]+', '-', ':'.join(finding_parts)).strip('-')
    return {
        'id': finding_id,
        'skill': skill,
        'case_id': case_id,
        'status': status,
        'check': check,
        'message': message,
        'evidence': evidence,
    }


def _command_plane_tokens(command: str) -> tuple[str, ...]:
    try:
        tokens = tuple(shlex.split(command))
    except ValueError:
        return ()
    if not tokens:
        return ()
    if tokens[0] in {'di-effect', './di-effect'}:
        return tuple(token for token in tokens[1:] if token)
    return ()


def _join_cell(value: object) -> str:
    if not isinstance(value, list):
        return ''
    return escape_markdown_table_cell(', '.join(str(item) for item in value if str(item).strip()))
