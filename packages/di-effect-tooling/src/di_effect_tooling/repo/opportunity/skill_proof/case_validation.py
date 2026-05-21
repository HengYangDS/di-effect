"""Skill proof case validation helpers.

Responsibility: validate individual static proof cases and build normalized case findings.
Usage: called by the aggregate skill proof report builder.
Boundary: validates references and command-plane registration; never executes prompts or commands.
"""

# ============================================================================
# Imports
# ============================================================================

import re
import shlex
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.opportunity.skill_proof.contract import PROOF_CASE_KINDS
from di_effect_tooling.repo.opportunity.skill_proof.contract import proof_string_sequence
from di_effect_tooling.repo.opportunity.skill_proof.contract import resolve_repo_relative_path
from di_effect_tooling.repo.opportunity.skill_proof.validation.strength import (
    proof_case_has_weak_relation_acceptance,
)
from di_effect_tooling.repo.opportunity.skill_proof.validation.strength import (
    proof_case_primary_suite_mismatch,
)
from di_effect_tooling.repo.opportunity.skill_proof.validation.strength import (
    proof_case_should_check_relation_acceptance,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_prefix,
)

# ============================================================================
# Types and Constants
# ============================================================================

STATUS_FAIL = 'fail'
STATUS_OK = 'pass'
STATUS_WARN = 'warn'

# ============================================================================
# Public API
# ============================================================================


def evaluate_case(
    *,
    root: Path,
    skill_name: str,
    proof_rel: str,
    index: int,
    case: Mapping[object, object],
    known_skill_names: frozenset[str],
) -> list[dict[str, object]]:
    """Validate one skill proof case mapping."""
    findings: list[dict[str, object]] = []
    case_id = str(case.get('id') or f'case-{index}').strip()
    prompt = str(case.get('prompt') or '').strip()
    if not str(case.get('id') or '').strip():
        findings.append(
            case_finding(skill_name, case_id, 'proof_case_missing_id', 'case id is required')
        )
    if not prompt:
        findings.append(
            case_finding(skill_name, case_id, 'proof_case_missing_prompt', 'prompt is required')
        )
    kind = str(case.get('kind') or '').strip()
    expected_skills = proof_string_sequence(case.get('expected_skills'))
    forbidden_skills = proof_string_sequence(case.get('forbidden_skills'))
    validation_commands = proof_string_sequence(case.get('validation_commands'))
    expected_primary_skill = str(case.get('expected_primary_skill') or '').strip()
    expected_supporting_skills = proof_string_sequence(case.get('expected_supporting_skills'))
    acceptance = proof_string_sequence(case.get('acceptance'))
    if kind not in PROOF_CASE_KINDS:
        findings.append(
            case_finding(
                skill_name,
                case_id,
                'proof_case_kind_invalid',
                f'kind must be one of {sorted(PROOF_CASE_KINDS)!r}',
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
            expected_primary_skill=expected_primary_skill,
            expected_supporting_skills=expected_supporting_skills,
            acceptance=acceptance,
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
            field='expected_primary_skill',
            skills=(expected_primary_skill,) if expected_primary_skill else (),
            known_skill_names=known_skill_names,
        )
    )
    findings.extend(
        _unknown_skill_findings(
            skill_name=skill_name,
            case_id=case_id,
            field='expected_supporting_skills',
            skills=expected_supporting_skills,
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
            paths=proof_string_sequence(case.get('expected_pre_reads')),
        )
    )
    findings.extend(
        _validation_command_findings(
            skill_name=skill_name,
            case_id=case_id,
            commands=validation_commands,
        )
    )
    if not acceptance:
        findings.append(
            case_finding(
                skill_name,
                case_id,
                'proof_case_missing_acceptance',
                'acceptance statements are recommended for durable proof evidence',
                status=STATUS_WARN,
            )
        )
    for finding_row in findings:
        finding_row['evidence'] = proof_rel
    return findings


def case_result(
    skill: str,
    case_id: str,
    kind: str,
    prompt: str,
    findings: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    """Build one normalized case-result row."""
    status = STATUS_OK
    if any(row.get('status') == STATUS_FAIL for row in findings):
        status = STATUS_FAIL
    elif any(row.get('status') == STATUS_WARN for row in findings):
        status = STATUS_WARN
    return {
        'skill': skill,
        'case_id': case_id,
        'kind': kind,
        'status': status,
        'prompt': prompt,
        'finding_count': len(findings),
    }


def case_finding(
    skill: str,
    case_id: str,
    check: str,
    message: str,
    *,
    status: str = STATUS_FAIL,
) -> dict[str, object]:
    """Build one normalized case finding."""
    return finding(
        skill=skill,
        case_id=case_id,
        status=status,
        check=check,
        message=message,
        evidence='',
    )


def finding(
    *,
    skill: str,
    case_id: str,
    status: str,
    check: str,
    message: str,
    evidence: str,
) -> dict[str, object]:
    """Build one normalized skill proof finding."""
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


# ============================================================================
# Private Helpers
# ============================================================================


def _case_expectation_findings(
    *,
    skill_name: str,
    case_id: str,
    kind: str,
    expected_skills: Sequence[str],
    forbidden_skills: Sequence[str],
    validation_commands: Sequence[str],
    expected_primary_skill: str,
    expected_supporting_skills: Sequence[str],
    acceptance: Sequence[str],
) -> list[dict[str, object]]:
    findings = []
    if kind == 'positive_activation' and skill_name not in expected_skills:
        findings.append(
            case_finding(
                skill_name,
                case_id,
                'proof_case_missing_expected_skill',
                f'positive_activation must expect {skill_name!r}',
            )
        )
    if kind == 'negative_activation' and skill_name not in forbidden_skills:
        findings.append(
            case_finding(
                skill_name,
                case_id,
                'proof_case_missing_forbidden_skill',
                f'negative_activation must forbid {skill_name!r}',
            )
        )
    if kind == 'boundary_activation' and not (expected_skills or forbidden_skills):
        findings.append(
            case_finding(
                skill_name,
                case_id,
                'proof_case_missing_expectation',
                'boundary_activation must name expected_skills or forbidden_skills',
            )
        )
    if kind == 'closure_validation' and not validation_commands:
        findings.append(
            case_finding(
                skill_name,
                case_id,
                'proof_case_missing_validation',
                'closure_validation must name validation_commands',
            )
        )
    if kind in {'composition_activation', 'conflict_resolution'} and not expected_primary_skill:
        findings.append(
            case_finding(
                skill_name,
                case_id,
                'proof_case_missing_primary_skill',
                f'{kind} must name expected_primary_skill',
            )
        )
    if kind == 'composition_activation' and not expected_supporting_skills:
        findings.append(
            case_finding(
                skill_name,
                case_id,
                'proof_case_missing_supporting_skill',
                'composition_activation must name expected_supporting_skills',
            )
        )
    if proof_case_primary_suite_mismatch(
        skill_name=skill_name,
        kind=kind,
        expected_primary_skill=expected_primary_skill,
    ):
        findings.append(
            case_finding(
                skill_name,
                case_id,
                'proof_case_primary_suite_mismatch',
                f'{kind} should live under expected_primary_skill {expected_primary_skill!r}',
                status=STATUS_WARN,
            )
        )
    if proof_case_should_check_relation_acceptance(
        kind=kind,
        expected_primary_skill=expected_primary_skill,
        expected_supporting_skills=expected_supporting_skills,
    ) and proof_case_has_weak_relation_acceptance(kind=kind, acceptance=acceptance):
        findings.append(
            case_finding(
                skill_name,
                case_id,
                'proof_case_weak_relation_acceptance',
                f'{kind} acceptance should name the primary/supporting or conflict boundary',
                status=STATUS_WARN,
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
            case_finding(
                skill_name,
                case_id,
                'proof_case_unknown_skill',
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
            case_finding(
                skill_name,
                case_id,
                'proof_case_missing_pre_read',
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
            case_finding(
                skill_name,
                case_id,
                'proof_case_command_unresolved',
                f'validation command is not a registered di-effect command: {command}',
            )
        )
    return findings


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
