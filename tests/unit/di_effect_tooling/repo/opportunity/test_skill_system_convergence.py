"""Tests for skill-system convergence posture."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_tooling.repo.opportunity._skill_convergence import STATUS_CLOSED
from di_effect_tooling.repo.opportunity._skill_convergence import STATUS_KNOWN_RESIDUAL
from di_effect_tooling.repo.opportunity._skill_convergence import build_skill_system_convergence
from di_effect_tooling.repo.opportunity._skill_convergence import (
    render_skill_system_convergence_markdown_lines,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _proof_report(*, summary_overrides: Mapping[str, int] | None = None) -> dict[str, object]:
    summary: dict[str, object] = {
        'case_count': 97,
        'failing_finding_count': 0,
        'warning_finding_count': 0,
        'required_relation_uncovered_count': 0,
        'recommended_relation_uncovered_count': 0,
        'primary_owner_conflict_count': 0,
        'retired_name_residue_count': 0,
    }
    if summary_overrides:
        summary.update(summary_overrides)
    return {
        'summary': summary,
        'results': [
            _passing_case('di-effect-quality-gate-triage', 'local-gate-vs-ci-runtime-conflict'),
            _passing_case('di-effect-quality-gate-triage', 'quality-closure-validation'),
            _passing_case('di-effect-ci-runtime-parity-diagnosis', 'ci-drift-closure-validation'),
            _passing_case(
                'di-effect-ci-runtime-parity-diagnosis',
                'remote-gitlab-pipeline-status-capture-closeout',
            ),
            _passing_case(
                'di-effect-repo-infrastructure-governance',
                'gitlab-project-surface-evidence-residual',
            ),
        ],
    }


def _passing_case(skill: str, case_id: str) -> dict[str, object]:
    return {'skill': skill, 'case_id': case_id, 'status': 'pass'}


def _coverage_matrix(*, uncovered: int) -> dict[str, object]:
    return {'summary': {'uncovered_required_scope_count': uncovered}}


def _evidence_storage(*, projection_candidates: int) -> dict[str, object]:
    return {
        'jsonl_file_count': 8,
        'large_jsonl_count': 3,
        'projection_candidate_count': projection_candidates,
        'total_jsonl_size_class': '>=10MB',
    }


def _families(payload: Mapping[str, object]) -> list[Mapping[str, object]]:
    families = payload.get('families')
    assert isinstance(families, list)
    return [row for row in families if isinstance(row, Mapping)]


def _family_index(payload: Mapping[str, object]) -> dict[str, Mapping[str, object]]:
    return {str(row['family']): row for row in _families(payload)}


# ============================================================================
# Tests
# ============================================================================


def test_skill_system_convergence_closes_when_all_known_gates_are_clean() -> None:
    payload = build_skill_system_convergence(
        opportunities=[],
        coverage_matrix=_coverage_matrix(uncovered=0),
        evidence_storage=_evidence_storage(projection_candidates=0),
        proof_report=_proof_report(),
    )

    assert payload['summary'] == {
        'family_count': 7,
        'closed_count': 7,
        'known_residual_count': 0,
        'deferred_owned_count': 0,
        'unknown_count': 0,
        'terminal_status': STATUS_CLOSED,
    }
    assert {row['status'] for row in _families(payload)} == {STATUS_CLOSED}


def test_skill_system_convergence_scopes_storage_candidates_to_storage_family() -> None:
    payload = build_skill_system_convergence(
        opportunities=[
            {
                'skill': 'di-effect-skill-portfolio-governance',
                'issue': 'evidence_storage_projection_candidate',
            }
        ],
        coverage_matrix=_coverage_matrix(uncovered=0),
        evidence_storage=_evidence_storage(projection_candidates=1),
        proof_report=_proof_report(),
    )

    families = _family_index(payload)
    assert families['activation_discovery']['status'] == STATUS_CLOSED
    assert families['evidence_storage']['status'] == STATUS_KNOWN_RESIDUAL
    assert payload['summary']['known_residual_count'] == 1


def test_skill_system_convergence_surfaces_proof_relation_residuals() -> None:
    proof_report = _proof_report(
        summary_overrides={
            'failing_finding_count': 1,
            'required_relation_uncovered_count': 1,
        }
    )

    payload = build_skill_system_convergence(
        opportunities=[{'issue': 'stale_skill_proof_projection'}],
        coverage_matrix=_coverage_matrix(uncovered=0),
        evidence_storage=_evidence_storage(projection_candidates=0),
        proof_report=proof_report,
    )

    families = _family_index(payload)
    assert families['activation_proof_relations']['status'] == STATUS_KNOWN_RESIDUAL
    assert 'proof residuals=3' in str(families['activation_proof_relations']['evidence'])


def test_skill_system_convergence_markdown_renders_phase_rows() -> None:
    payload = build_skill_system_convergence(
        opportunities=[],
        coverage_matrix=_coverage_matrix(uncovered=0),
        evidence_storage=_evidence_storage(projection_candidates=0),
        proof_report=_proof_report(),
    )

    markdown = '\n'.join(render_skill_system_convergence_markdown_lines(payload))

    assert '## Skill System Convergence' in markdown
    assert '- Terminal status: closed' in markdown
    assert (
        '| 0 | activation_discovery | closed | `di-effect-skill-portfolio-governance` |' in markdown
    )
    assert (
        '| 6 | gitlab_project_governance | closed | `di-effect-repo-infrastructure-governance` |'
        in markdown
    )
