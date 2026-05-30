"""Skill system convergence posture projection.

Responsibility: derive one bounded closeout posture from skill scan, proof, storage, and coverage
signals.
Usage: called by the skill opportunity report; not a new registry or proof ledger.
Boundary: read-only report synthesis only.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

from di_effect_tooling.repo.opportunity.skill_proof.contract import escape_markdown_table_cell
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

STATUS_CLOSED = 'closed'
STATUS_KNOWN_RESIDUAL = 'known_residual'
STATUS_DEFERRED_OWNED = 'deferred_owned'

_SKILL_PORTFOLIO = 'di-effect-skill-portfolio-governance'
_QUALITY_GATE = 'di-effect-quality-gate-triage'
_CI_RUNTIME = 'di-effect-ci-runtime-parity-diagnosis'
_REPO_INFRA = 'di-effect-repo-infrastructure-governance'

_EVIDENCE_STORAGE_ISSUE = 'evidence_storage_projection_candidate'
_STALE_PROOF_PROJECTION_ISSUE = 'stale_skill_proof_projection'
_GITLAB_PROJECT_SURFACE_ISSUE = 'gitlab_project_surface_residual_evidence'

_PROOF_RESIDUAL_SUMMARY_KEYS = (
    'failing_finding_count',
    'warning_finding_count',
    'required_relation_uncovered_count',
    'recommended_relation_uncovered_count',
    'primary_owner_conflict_count',
    'retired_name_residue_count',
)

# ============================================================================
# Public API
# ============================================================================


def build_skill_system_convergence(
    *,
    opportunities: object,
    coverage_matrix: Mapping[str, object],
    evidence_storage: Mapping[str, object],
    proof_report: Mapping[str, object],
) -> dict[str, object]:
    """Build a MECE closeout posture for the current skill-system batch."""
    opportunity_rows = _mapping_rows(opportunities)
    proof_summary = mapping_or_empty(proof_report.get('summary'))
    proof_results = _mapping_rows(proof_report.get('results'))
    coverage_summary = mapping_or_empty(coverage_matrix.get('summary'))
    family_rows = [
        _activation_discovery_family(opportunity_rows),
        _proof_relations_family(proof_summary, opportunity_rows),
        _evidence_storage_family(evidence_storage),
        _gate_layering_family(proof_results),
        _ci_runtime_family(proof_results, opportunity_rows),
        _repo_governance_family(coverage_summary, proof_summary),
        _gitlab_surface_family(proof_results, opportunity_rows),
    ]
    return {
        'version': 1,
        'summary': _summary(family_rows),
        'families': family_rows,
    }


def render_skill_system_convergence_markdown_lines(value: object) -> list[str]:
    """Render the skill system convergence section for the opportunity report."""
    payload = mapping_or_empty(value)
    if not payload:
        return []
    summary = mapping_or_empty(payload.get('summary'))
    family_rows = _mapping_rows(payload.get('families'))
    lines = [
        '',
        '## Skill System Convergence',
        '',
        f'- Terminal status: {summary.get("terminal_status", STATUS_KNOWN_RESIDUAL)}',
        f'- Closed families: {summary.get("closed_count", 0)}',
        f'- Known residual families: {summary.get("known_residual_count", 0)}',
        f'- Deferred owned families: {summary.get("deferred_owned_count", 0)}',
        f'- Unknown families: {summary.get("unknown_count", 0)}',
        '',
        '| Phase | Family | Status | Owner Skill | Evidence | Next Gate |',
        '| --- | --- | --- | --- | --- | --- |',
    ]
    if not family_rows:
        lines.append('| _none_ | _none_ | closed | _none_ | _no convergence families_ | _none_ |')
        return lines
    for row in family_rows:
        lines.append(
            '| {} | {} | {} | `{}` | {} | `{}` |'.format(
                escape_markdown_table_cell(row.get('phase')),
                escape_markdown_table_cell(row.get('family')),
                escape_markdown_table_cell(row.get('status')),
                escape_markdown_table_cell(row.get('owner_skill')),
                escape_markdown_table_cell(row.get('evidence')),
                escape_markdown_table_cell(row.get('next_gate')),
            )
        )
    return lines


# ============================================================================
# Private Helpers
# ============================================================================


def _activation_discovery_family(
    opportunity_rows: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    residuals = [
        row
        for row in opportunity_rows
        if str(row.get('issue') or '')
        not in {_EVIDENCE_STORAGE_ISSUE, _STALE_PROOF_PROJECTION_ISSUE}
    ]
    count = len(residuals)
    return _family(
        phase='0',
        family='activation_discovery',
        owner_skill=_SKILL_PORTFOLIO,
        status=STATUS_KNOWN_RESIDUAL if count else STATUS_CLOSED,
        evidence=f'non-storage skill opportunity residuals={count}',
        next_gate='./di-effect repo opportunity skill-scan --check',
    )


def _proof_relations_family(
    proof_summary: Mapping[str, object],
    opportunity_rows: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    residual_count = _proof_residual_count(proof_summary) + sum(
        1
        for row in opportunity_rows
        if str(row.get('issue') or '') == _STALE_PROOF_PROJECTION_ISSUE
    )
    return _family(
        phase='1',
        family='activation_proof_relations',
        owner_skill=_SKILL_PORTFOLIO,
        status=STATUS_KNOWN_RESIDUAL if residual_count else STATUS_CLOSED,
        evidence=(
            'proof residuals={}; cases={}; relation_gaps={}/{}'.format(
                residual_count,
                _int_value(proof_summary.get('case_count')),
                _int_value(proof_summary.get('required_relation_uncovered_count')),
                _int_value(proof_summary.get('recommended_relation_uncovered_count')),
            )
        ),
        next_gate='./di-effect repo opportunity skill-proof --check --fail-on-findings',
    )


def _evidence_storage_family(evidence_storage: Mapping[str, object]) -> dict[str, object]:
    projection_candidate_count = _int_value(evidence_storage.get('projection_candidate_count'))
    return _family(
        phase='2',
        family='evidence_storage',
        owner_skill=_SKILL_PORTFOLIO,
        status=STATUS_KNOWN_RESIDUAL if projection_candidate_count else STATUS_CLOSED,
        evidence=(
            'jsonl_files={}; large_jsonl={}; projection_candidates={}; size_class={}'.format(
                _int_value(evidence_storage.get('jsonl_file_count')),
                _int_value(evidence_storage.get('large_jsonl_count')),
                projection_candidate_count,
                str(evidence_storage.get('total_jsonl_size_class') or '<1MB'),
            )
        ),
        next_gate='./di-effect repo opportunity skill-scan --check',
    )


def _gate_layering_family(proof_results: Sequence[Mapping[str, object]]) -> dict[str, object]:
    required_cases = (
        ('di-effect-quality-gate-triage', 'local-gate-vs-ci-runtime-conflict'),
        ('di-effect-quality-gate-triage', 'quality-closure-validation'),
    )
    missing = _missing_passed_cases(proof_results, required_cases)
    return _family(
        phase='3',
        family='gate_layering',
        owner_skill=_QUALITY_GATE,
        status=STATUS_KNOWN_RESIDUAL if missing else STATUS_CLOSED,
        evidence=_case_evidence('required local-vs-remote gate proof cases', missing),
        next_gate='./di-effect policy run --profile fast-cached --working-tree-scope',
    )


def _ci_runtime_family(
    proof_results: Sequence[Mapping[str, object]],
    opportunity_rows: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    required_cases = (
        ('di-effect-ci-runtime-parity-diagnosis', 'ci-drift-closure-validation'),
        ('di-effect-ci-runtime-parity-diagnosis', 'remote-gitlab-pipeline-status-capture-closeout'),
    )
    missing = _missing_passed_cases(proof_results, required_cases)
    residual_count = sum(1 for row in opportunity_rows if row.get('skill') == _CI_RUNTIME)
    return _family(
        phase='4',
        family='ci_runtime_evidence',
        owner_skill=_CI_RUNTIME,
        status=STATUS_KNOWN_RESIDUAL if missing or residual_count else STATUS_CLOSED,
        evidence=(
            '{}; ci_runtime_opportunities={}'.format(
                _case_evidence('required hosted CI proof cases', missing),
                residual_count,
            )
        ),
        next_gate=(
            './di-effect ci evidence gitlab-pipelines --project 389 --ref dev --ref master '
            '--include-jobs'
        ),
    )


def _repo_governance_family(
    coverage_summary: Mapping[str, object],
    proof_summary: Mapping[str, object],
) -> dict[str, object]:
    uncovered = _int_value(coverage_summary.get('uncovered_required_scope_count'))
    primary_conflicts = _int_value(proof_summary.get('primary_owner_conflict_count'))
    retired_residue = _int_value(proof_summary.get('retired_name_residue_count'))
    residual_count = uncovered + primary_conflicts + retired_residue
    return _family(
        phase='5',
        family='repo_governance_surfaces',
        owner_skill=_REPO_INFRA,
        status=STATUS_KNOWN_RESIDUAL if residual_count else STATUS_CLOSED,
        evidence=(
            f'uncovered_required_scope={uncovered}; '
            f'primary_owner_conflicts={primary_conflicts}; '
            f'retired_name_residue={retired_residue}'
        ),
        next_gate='./di-effect control-plane check skill-activation --working-tree-scope',
    )


def _gitlab_surface_family(
    proof_results: Sequence[Mapping[str, object]],
    opportunity_rows: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    required_cases = (
        ('di-effect-repo-infrastructure-governance', 'gitlab-project-surface-evidence-residual'),
    )
    missing = _missing_passed_cases(proof_results, required_cases)
    residual_count = sum(
        1
        for row in opportunity_rows
        if str(row.get('issue') or '') == _GITLAB_PROJECT_SURFACE_ISSUE
    )
    return _family(
        phase='6',
        family='gitlab_project_governance',
        owner_skill=_REPO_INFRA,
        status=STATUS_KNOWN_RESIDUAL if missing or residual_count else STATUS_CLOSED,
        evidence=(
            '{}; gitlab_project_surface_opportunities={}'.format(
                _case_evidence('required GitLab project-surface proof case', missing),
                residual_count,
            )
        ),
        next_gate="GITLAB_HOST=192.168.64.101:18086 glab api 'projects/389/pipelines?per_page=8'",
    )


def _family(
    *,
    phase: str,
    family: str,
    owner_skill: str,
    status: str,
    evidence: str,
    next_gate: str,
) -> dict[str, object]:
    return {
        'phase': phase,
        'family': family,
        'status': status,
        'owner_skill': owner_skill,
        'evidence': evidence,
        'next_gate': next_gate,
    }


def _summary(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    closed_count = _status_count(rows, STATUS_CLOSED)
    known_residual_count = _status_count(rows, STATUS_KNOWN_RESIDUAL)
    deferred_count = _status_count(rows, STATUS_DEFERRED_OWNED)
    unknown_count = sum(
        1
        for row in rows
        if str(row.get('status') or '')
        not in {STATUS_CLOSED, STATUS_KNOWN_RESIDUAL, STATUS_DEFERRED_OWNED}
    )
    terminal_status = STATUS_CLOSED
    if unknown_count or known_residual_count:
        terminal_status = STATUS_KNOWN_RESIDUAL
    elif deferred_count:
        terminal_status = STATUS_DEFERRED_OWNED
    return {
        'family_count': len(rows),
        'closed_count': closed_count,
        'known_residual_count': known_residual_count,
        'deferred_owned_count': deferred_count,
        'unknown_count': unknown_count,
        'terminal_status': terminal_status,
    }


def _proof_residual_count(summary: Mapping[str, object]) -> int:
    return sum(_int_value(summary.get(key)) for key in _PROOF_RESIDUAL_SUMMARY_KEYS)


def _status_count(rows: Sequence[Mapping[str, object]], status: str) -> int:
    return sum(1 for row in rows if row.get('status') == status)


def _missing_passed_cases(
    proof_results: Sequence[Mapping[str, object]],
    required_cases: Sequence[tuple[str, str]],
) -> list[str]:
    missing: list[str] = []
    for skill_name, case_id in required_cases:
        if not _has_passed_case(proof_results, skill_name=skill_name, case_id=case_id):
            missing.append(f'{skill_name}:{case_id}')
    return missing


def _has_passed_case(
    proof_results: Sequence[Mapping[str, object]],
    *,
    skill_name: str,
    case_id: str,
) -> bool:
    return any(
        row.get('skill') == skill_name
        and row.get('case_id') == case_id
        and row.get('status') == 'pass'
        for row in proof_results
    )


def _case_evidence(label: str, missing: Sequence[str]) -> str:
    if not missing:
        return f'{label}=pass'
    return '{}=missing({})'.format(label, ', '.join(missing))


def _mapping_rows(value: object) -> list[Mapping[str, object]]:
    if not isinstance(value, list):
        return []
    rows: list[Mapping[str, object]] = []
    for row in value:
        if isinstance(row, Mapping):
            rows.append(cast(Mapping[str, object], row))
    return rows


def _int_value(value: object) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    text = str(value or '').strip()
    if text.isdigit():
        return int(text)
    return 0
