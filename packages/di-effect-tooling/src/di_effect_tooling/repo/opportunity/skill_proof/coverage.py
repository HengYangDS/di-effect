"""Skill proof coverage classification.

Responsibility: classify which tracked skills have or should have skill proof coverage.
Usage: called by the skill-proof report builder to expose portfolio-level proof gaps.
Boundary: static local analysis only; does not create proof suites or execute prompts.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.opportunity.skill_proof.contract import PROOF_REQUIRED_TOKENS
from di_effect_tooling.repo.opportunity.skill_proof.contract import repo_relative_path
from di_effect_tooling.repo.opportunity.skill_proof.proofs import skill_proof_suite
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import load_contract_payload
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

COVERAGE_COVERED = 'covered'
COVERAGE_OPTIONAL = 'optional'
COVERAGE_RECOMMENDED = 'recommended'
COVERAGE_REQUIRED = 'required'
_STATUS_FAIL = 'fail'
_STATUS_WARN = 'warn'
_CRITICAL_INTENT_TOKENS = frozenset(
    (
        'activation',
        'bootstrap',
        'ci',
        'control-plane',
        'coordination',
        'docs',
        'mcp',
        'openspec',
        'quality',
        'repo-baseline',
        'routing',
        'skill',
        'ssot',
    )
)
_GOVERNED_PATH_PREFIXES = (
    '.aiassistant/',
    '.config/',
    '.githooks/',
    '.github/',
    '.gitlab/',
    'docs/',
    'openspec/',
    'packages/',
    'resources/',
    'rules/',
    'skills/',
    'system/',
    'tests/',
    'tools/',
)
_GOVERNED_ROOT_FILES = frozenset(
    (
        '.gitlab-ci.yml',
        'conftest.py',
        'di-effect',
        'justfile',
        'pixi.lock',
        'pixi.toml',
        'pyproject.toml',
        'repo_path_bootstrap.py',
        'sitecustomize.py',
        'tox.ini',
    )
)
_RECOMMENDED_REASON_THRESHOLD = 1
_VALIDATION_BLAST_RADIUS_THRESHOLD = 4

# ============================================================================
# Public API
# ============================================================================


def load_skill_activation_contract_rows(root: Path) -> tuple[Mapping[str, object], ...]:
    """Load normalized skill activation contract rows."""
    try:
        payload = load_contract_payload(root)
    except (OSError, TypeError, ValueError):
        return ()
    return tuple(mapping_sequence(payload.get('skills')))


def known_skill_names(
    *,
    root: Path,
    skills_root: Path,
    rows: Sequence[Mapping[str, object]],
) -> frozenset[str]:
    """Return skill names known from activation contracts and tracked skill directories."""
    names = {str(row['name']) for row in rows if isinstance(row.get('name'), str)}
    if skills_root.is_dir():
        for skill_dir in skills_root.iterdir():
            if skill_dir.is_dir() and (skill_dir / 'SKILL.md').is_file():
                names.add(skill_dir.name)
    if not names and (root / skills_root).is_dir():
        for skill_dir in (root / skills_root).iterdir():
            if skill_dir.is_dir() and (skill_dir / 'SKILL.md').is_file():
                names.add(skill_dir.name)
    return frozenset(names)


def build_skill_proof_coverage(
    *,
    root: Path,
    skills_root: Path,
    contract_rows: Sequence[Mapping[str, object]],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Build portfolio-level skill proof coverage rows and non-case findings."""
    contract_index = {
        str(row['name']): row for row in contract_rows if isinstance(row.get('name'), str)
    }
    coverage_rows = []
    findings = []
    for skill_dir in sorted(path for path in skills_root.iterdir() if path.is_dir()):
        skill_md = skill_dir / 'SKILL.md'
        if not skill_md.is_file():
            continue
        contract = contract_index.get(skill_dir.name)
        row = _coverage_row(
            root=root,
            skill_dir=skill_dir,
            skill_md=skill_md,
            contract=contract,
        )
        coverage_rows.append(row)
        finding = _coverage_finding(row)
        if finding is not None:
            findings.append(finding)
    return coverage_rows, findings


def summarize_skill_proof_coverage(
    coverage_rows: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    """Summarize skill proof coverage row status counts."""
    return {
        'skill_count': len(coverage_rows),
        'covered_skill_count': _count_status(coverage_rows, COVERAGE_COVERED),
        'coverage_required_count': _count_status(coverage_rows, COVERAGE_REQUIRED),
        'coverage_recommended_count': _count_status(coverage_rows, COVERAGE_RECOMMENDED),
        'coverage_optional_count': _count_status(coverage_rows, COVERAGE_OPTIONAL),
        'coverage_gap_count': sum(
            1
            for row in coverage_rows
            if row.get('status') in {COVERAGE_REQUIRED, COVERAGE_RECOMMENDED}
        ),
    }


def skill_proof_recommendation_reasons(contract: Mapping[str, object] | None) -> list[str]:
    """Return activation-contract-derived recommendation reasons for one skill."""
    return _recommended_reasons(contract)


# ============================================================================
# Private Helpers
# ============================================================================


def _coverage_row(
    *,
    root: Path,
    skill_dir: Path,
    skill_md: Path,
    contract: Mapping[str, object] | None,
) -> dict[str, object]:
    skill_text = read_text(skill_md, encoding='utf-8')
    has_proof_suite = skill_proof_suite(root=root, skill_name=skill_dir.name) is not None
    required_reasons = _required_reasons(skill_text)
    recommended_reasons = _recommended_reasons(contract)
    status = _coverage_status(
        has_proof_suite=has_proof_suite,
        required_reasons=required_reasons,
        recommended_reasons=recommended_reasons,
    )
    return {
        'skill': skill_dir.name,
        'status': status,
        'has_proof_suite': has_proof_suite,
        'required_reasons': required_reasons,
        'recommended_reasons': recommended_reasons,
        'evidence': repo_relative_path(root, skill_md),
    }


def _coverage_status(
    *,
    has_proof_suite: bool,
    required_reasons: Sequence[str],
    recommended_reasons: Sequence[str],
) -> str:
    if has_proof_suite:
        return COVERAGE_COVERED
    if required_reasons:
        return COVERAGE_REQUIRED
    if len(recommended_reasons) >= _RECOMMENDED_REASON_THRESHOLD:
        return COVERAGE_RECOMMENDED
    return COVERAGE_OPTIONAL


def _required_reasons(skill_text: str) -> list[str]:
    lowered_text = skill_text.lower()
    if any(token in lowered_text for token in PROOF_REQUIRED_TOKENS):
        return ['skill_proof_guidance']
    return []


def _recommended_reasons(contract: Mapping[str, object] | None) -> list[str]:
    if contract is None:
        return []
    reasons = []
    intent_tokens = set(string_sequence(contract.get('intent_tokens')))
    if intent_tokens & _CRITICAL_INTENT_TOKENS:
        reasons.append('critical_activation_intent')
    if _has_governed_path_scope(string_sequence(contract.get('path_globs'))):
        reasons.append('governed_path_scope')
    if len(string_sequence(contract.get('post_checks'))) >= _VALIDATION_BLAST_RADIUS_THRESHOLD:
        reasons.append('high_validation_blast_radius')
    if {'guard', 'coordinator'} & set(string_sequence(contract.get('broadcast_targets'))):
        reasons.append('coordination_or_guard_broadcast')
    return reasons


def _has_governed_path_scope(path_globs: Sequence[str]) -> bool:
    for path_glob in path_globs:
        stripped = path_glob.strip()
        normalized = stripped.removesuffix('/**')
        if normalized in _GOVERNED_ROOT_FILES:
            return True
        for prefix in _GOVERNED_PATH_PREFIXES:
            if stripped.startswith(prefix) or normalized == prefix.rstrip('/'):
                return True
    return False


def _coverage_finding(row: Mapping[str, object]) -> dict[str, object] | None:
    status = str(row.get('status') or '')
    if status == COVERAGE_REQUIRED:
        return _finding(
            skill=str(row.get('skill') or ''),
            status=_STATUS_FAIL,
            check='proof_coverage_required',
            message='skill-proof guidance requires proof coverage',
            evidence=str(row.get('evidence') or ''),
        )
    if status == COVERAGE_RECOMMENDED:
        return _finding(
            skill=str(row.get('skill') or ''),
            status=_STATUS_WARN,
            check='proof_coverage_recommended',
            message='high-impact skill should add skill proof coverage when next edited',
            evidence=str(row.get('evidence') or ''),
        )
    return None


def _finding(
    *,
    skill: str,
    status: str,
    check: str,
    message: str,
    evidence: str,
) -> dict[str, object]:
    finding_id = re.sub(r'[^A-Za-z0-9_.:-]+', '-', f'{skill}:coverage:{check}').strip('-')
    return {
        'id': finding_id,
        'skill': skill,
        'case_id': '',
        'status': status,
        'check': check,
        'message': message,
        'evidence': evidence,
    }


def _count_status(coverage_rows: Sequence[Mapping[str, object]], status: str) -> int:
    return sum(1 for row in coverage_rows if row.get('status') == status)
