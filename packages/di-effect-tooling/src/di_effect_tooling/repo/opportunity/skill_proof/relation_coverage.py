"""Skill proof relation coverage projection.

Responsibility: compare activation-contract skill relations with proof cases that exercise them.
Usage: called by the skill-proof report builder to expose unproved relation posture.
Boundary: read-only projection only; activation contracts remain the relation authority.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.opportunity.skill_proof.case_validation import STATUS_WARN
from di_effect_tooling.repo.opportunity.skill_proof.contract import proof_is_sequence
from di_effect_tooling.repo.opportunity.skill_proof.contract import proof_string_sequence
from di_effect_tooling.repo.opportunity.skill_proof.proofs import SKILL_PROOFS_PATH
from di_effect_tooling.repo.opportunity.skill_proof.proofs import skill_proof_suites
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import POLICY_PATH
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

RELATION_COVERED = 'covered'
RELATION_UNCOVERED = 'uncovered'
_RELATION_MAY_COACTIVATE = 'may_coactivate'
_RELATION_SUPPORTS = 'supports'
_RELATION_EXCLUDES = 'excludes'
_COMPOSITION_KIND = 'composition_activation'
_CONFLICT_KIND = 'conflict_resolution'
_REQUIRED_RELATION_PROOF_TYPES = frozenset((_RELATION_SUPPORTS, _RELATION_EXCLUDES))

# ============================================================================
# Public API
# ============================================================================


def build_skill_relation_proof_coverage(
    *,
    root: Path,
    contract_rows: Sequence[Mapping[str, object]],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Build relation proof coverage rows and warning findings."""
    proofed_relations = _proofed_relation_index(root)
    rows = []
    findings = []
    for relation in _declared_relation_rows(contract_rows):
        key = _relation_key(
            str(relation['relation']),
            str(relation['source_skill']),
            str(relation['target_skill']),
        )
        proof_cases = sorted(proofed_relations.get(key, ()))
        status = RELATION_COVERED if proof_cases else RELATION_UNCOVERED
        row = {
            **relation,
            'status': status,
            'proof_cases': proof_cases,
            'evidence': POLICY_PATH.as_posix(),
        }
        rows.append(row)
        finding = _relation_finding(row)
        if finding is not None:
            findings.append(finding)
    return rows, findings


def summarize_skill_relation_proof_coverage(
    relation_rows: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    """Summarize relation proof coverage row status counts."""
    required_rows = [
        row for row in relation_rows if row.get('relation') in _REQUIRED_RELATION_PROOF_TYPES
    ]
    return {
        'relation_count': len(relation_rows),
        'relation_covered_count': _count_status(relation_rows, RELATION_COVERED),
        'relation_uncovered_count': _count_status(relation_rows, RELATION_UNCOVERED),
        'required_relation_count': len(required_rows),
        'required_relation_covered_count': _count_status(required_rows, RELATION_COVERED),
        'required_relation_uncovered_count': _count_status(required_rows, RELATION_UNCOVERED),
        'may_coactivate_relation_count': _count_relation(
            relation_rows,
            _RELATION_MAY_COACTIVATE,
        ),
        'supports_relation_count': _count_relation(relation_rows, _RELATION_SUPPORTS),
        'excludes_relation_count': _count_relation(relation_rows, _RELATION_EXCLUDES),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _declared_relation_rows(
    contract_rows: Sequence[Mapping[str, object]],
) -> list[dict[str, object]]:
    seen: set[tuple[str, str, str]] = set()
    rows: list[dict[str, object]] = []
    for row in contract_rows:
        source = str(row.get('name') or '').strip()
        if not source:
            continue
        for relation in (
            _RELATION_MAY_COACTIVATE,
            _RELATION_SUPPORTS,
            _RELATION_EXCLUDES,
        ):
            for target in string_sequence(row.get(relation)):
                target_token = target.strip()
                if not target_token:
                    continue
                key = _relation_key(relation, source, target_token)
                if key in seen:
                    continue
                seen.add(key)
                _, normalized_source, normalized_target = key
                rows.append(
                    {
                        'relation': relation,
                        'source_skill': normalized_source,
                        'target_skill': normalized_target,
                    }
                )
    return sorted(
        rows,
        key=lambda item: (
            str(item['relation']),
            str(item['source_skill']),
            str(item['target_skill']),
        ),
    )


def _proofed_relation_index(root: Path) -> dict[tuple[str, str, str], set[str]]:
    proofed: dict[tuple[str, str, str], set[str]] = {}
    for suite_name, suite in skill_proof_suites(root).items():
        suite_mapping = mapping_or_empty(suite)
        cases = suite_mapping.get('cases')
        if not proof_is_sequence(cases):
            continue
        for index, case in enumerate(cases, start=1):
            if not isinstance(case, Mapping):
                continue
            case_mapping = mapping_or_empty(case)
            case_id = str(case_mapping.get('id') or f'case-{index}').strip()
            proof_case = f'{suite_name}:{case_id}'
            kind = str(case_mapping.get('kind') or '').strip()
            primary = str(case_mapping.get('expected_primary_skill') or '').strip()
            if kind == _COMPOSITION_KIND and primary:
                for supporting in proof_string_sequence(
                    case_mapping.get('expected_supporting_skills')
                ):
                    _add_proofed_relation(
                        proofed,
                        _RELATION_MAY_COACTIVATE,
                        primary,
                        supporting,
                        proof_case,
                    )
                    _add_proofed_relation(
                        proofed,
                        _RELATION_SUPPORTS,
                        supporting,
                        primary,
                        proof_case,
                    )
            if kind == _CONFLICT_KIND and primary:
                for forbidden in proof_string_sequence(case_mapping.get('forbidden_skills')):
                    _add_proofed_relation(
                        proofed,
                        _RELATION_EXCLUDES,
                        primary,
                        forbidden,
                        proof_case,
                    )
    return proofed


def _add_proofed_relation(
    proofed: dict[tuple[str, str, str], set[str]],
    relation: str,
    source: str,
    target: str,
    proof_case: str,
) -> None:
    proofed.setdefault(_relation_key(relation, source, target), set()).add(proof_case)


def _relation_key(relation: str, source: str, target: str) -> tuple[str, str, str]:
    if relation in {_RELATION_MAY_COACTIVATE, _RELATION_EXCLUDES}:
        left, right = sorted((source, target))
        return relation, left, right
    return relation, source, target


def _relation_finding(row: Mapping[str, object]) -> dict[str, object] | None:
    relation = str(row.get('relation') or '')
    if relation not in _REQUIRED_RELATION_PROOF_TYPES:
        return None
    if row.get('status') == RELATION_COVERED:
        return None
    source = str(row.get('source_skill') or '')
    target = str(row.get('target_skill') or '')
    return _finding(
        skill=source,
        relation=relation,
        target_skill=target,
        check='proof_relation_uncovered',
        message=f'declared {relation} relation lacks a proof case for {target}',
    )


def _finding(
    *,
    skill: str,
    relation: str,
    target_skill: str,
    check: str,
    message: str,
) -> dict[str, object]:
    finding_id = re.sub(
        r'[^A-Za-z0-9_.:-]+',
        '-',
        f'{skill}:relation:{relation}:{target_skill}:{check}',
    ).strip('-')
    return {
        'id': finding_id,
        'skill': skill,
        'case_id': '',
        'status': STATUS_WARN,
        'check': check,
        'relation': relation,
        'target_skill': target_skill,
        'message': message,
        'evidence': SKILL_PROOFS_PATH.as_posix(),
    }


def _count_status(rows: Sequence[Mapping[str, object]], status: str) -> int:
    return sum(1 for row in rows if row.get('status') == status)


def _count_relation(rows: Sequence[Mapping[str, object]], relation: str) -> int:
    return sum(1 for row in rows if row.get('relation') == relation)
