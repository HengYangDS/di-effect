"""Tests for di_effect_tooling.repo.governance_kernel.api."""

# ============================================================================
# Imports
# ============================================================================

from copy import deepcopy

import di_effect_tooling.repo.governance_kernel.api as module
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Tests
# ============================================================================


def test_resolve_claim_prefers_ordered_match_for_overlapping_path() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    resolution = module.resolve_governance_claim(profile, 'tools/mcp/README.md')

    assert resolution['claimId'] == 'mcp-assembly'
    assert set(resolution['matchedClaimIds']) == {'mcp-assembly', 'runtime-shells'}
    assert resolution['resolution'] == 'ordered'


def test_resolve_claim_uses_default_for_unclaimed_path() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    resolution = module.resolve_governance_claim(profile, 'pyproject.toml')

    assert resolution['claimId'] == 'capability-landscape'
    assert resolution['matchedClaimIds'] == []
    assert resolution['resolution'] == 'default'


def test_compile_plan_selects_cross_claim_commit_proof_by_path_scope() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(profile, ['packages/demo.py'], stage='commit')

    assert [item['id'] for item in plan['claims']] == ['capability-landscape']
    assert 'function-preservation' in [item['id'] for item in plan['principles']]
    assert [item['id'] for item in plan['proofSets']] == ['spec-deltas']
    assert plan['summary']['principleCount'] >= 1
    assert plan['summary']['proofSetCount'] == 1


def test_compile_plan_includes_execution_boundary_for_collaboration_profile_path() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(
        profile,
        ['.config/tooling/agents/profiles/interactive.toml'],
        stage='commit',
    )

    assert [item['id'] for item in plan['claims']] == ['collaboration-runtime']
    assert 'execution-boundary' in [item['id'] for item in plan['proofSets']]
    assert 'handoff-recovery-contract' not in [item['id'] for item in plan['proofSets']]


def test_compile_plan_includes_handoff_proof_for_handoff_report_path() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(
        profile,
        ['var/reports/agent_session_handoffs/2026-03-28/index.md'],
        stage='commit',
    )

    assert 'handoff-recovery-contract' in [item['id'] for item in plan['proofSets']]


def test_compile_plan_includes_provider_contract_proof_for_work_tracking_policy() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(
        profile,
        ['.config/tooling/repo/work_tracking.toml'],
        stage='commit',
    )

    assert [item['id'] for item in plan['claims']] == ['work-control']
    assert [item['id'] for item in plan['proofSets']] == [
        'work-tracking-provider-contract',
        'work-tracking-static',
    ]


def test_compile_plan_includes_agent_backend_contract_for_skill_interface_path() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(
        profile,
        ['skills/openspec-propose/agents/interface.yaml'],
        stage='commit',
    )

    assert [item['id'] for item in plan['claims']] == ['collaboration-runtime']
    assert [item['id'] for item in plan['proofSets']] == ['agent-backend-contract']


def test_compile_plan_includes_agent_backend_contract_for_skill_readme() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(profile, ['skills/README.md'], stage='commit')

    assert [item['id'] for item in plan['claims']] == ['collaboration-runtime']
    assert [item['id'] for item in plan['proofSets']] == ['agent-backend-contract']


def test_compile_plan_includes_agent_backend_contract_for_root_agents_entrypoint() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(profile, ['AGENTS.md'], stage='commit')

    assert [item['id'] for item in plan['claims']] == ['collaboration-runtime']
    assert [item['id'] for item in plan['proofSets']] == ['agent-backend-contract']


def test_compile_plan_includes_backend_and_doc_proofs_for_coordination_rule() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(
        profile,
        ['rules/agents/coordination.md'],
        stage='commit',
    )

    assert [item['id'] for item in plan['claims']] == ['collaboration-runtime']
    assert [item['id'] for item in plan['proofSets']] == [
        'agent-backend-contract',
        'doc-fast',
    ]


def test_validate_bootstrap_reports_unknown_proof_reference(monkeypatch) -> None:
    root = repo_root()
    profile = deepcopy(module.load_governance_kernel_profile(root))
    profile['claims']['kernel-governance']['proof_sets'] = ['missing-proof-set']

    monkeypatch.setattr(module, 'load_governance_kernel_profile', lambda _root=None: profile)

    issues = module.validate_governance_kernel_bootstrap(root)

    assert any('unknown proof set: missing-proof-set' in issue for issue in issues)


def test_compile_graph_includes_principles() -> None:
    root = repo_root()
    profile = module.load_governance_kernel_profile(root)
    exceptions_payload = module.load_governance_kernel_exceptions(root)
    principles_payload = module.load_governance_principles(root, profile=profile)

    graph = module.compile_governance_graph(
        profile,
        exceptions_payload,
        principles_payload=principles_payload,
    )

    assert 'principles' in graph
    assert any(item['id'] == 'identity-invariant' for item in graph['principles'])
    assert any(
        relation['from'] == 'identity-invariant' and relation['type'] == 'governs'
        for relation in graph['relationships']
    )


def test_validate_principle_coverage_reports_uncovered_required_claim(monkeypatch) -> None:
    root = repo_root()
    principles_payload = deepcopy(module.load_governance_principles(root))
    for principle in principles_payload['principle']:
        if 'capability-landscape' in principle.get('governed_claims', []):
            principle['governed_claims'] = [
                claim_id
                for claim_id in principle['governed_claims']
                if claim_id != 'capability-landscape'
            ]

    monkeypatch.setattr(
        module,
        'load_governance_principles',
        lambda _root=None, profile=None: principles_payload,
    )

    issues = module.validate_governance_principle_coverage(root)

    assert any('required claim is not covered: capability-landscape' in issue for issue in issues)


def test_validate_principle_coverage_reports_unknown_backend_exception_ref(monkeypatch) -> None:
    root = repo_root()
    exceptions_payload = deepcopy(module.load_governance_kernel_exceptions(root))
    exceptions_payload['entries'] = [
        {
            'id': 'tool-first.bad-backend-ref',
            'active': True,
            'claim_id': 'repoos-governance',
            'principle_ids': ['tool-first'],
            'tool_backend_ids': ['unknown-backend'],
            'owner': 'architecture-committee',
            'reason': 'Invalid backend waiver for regression test.',
            'created_utc': '2026-03-31T00:00:00Z',
            'expires_utc': '2026-04-30T00:00:00Z',
            'required_stage': 'scheduled',
        }
    ]

    monkeypatch.setattr(
        module,
        'load_governance_kernel_exceptions',
        lambda _root=None: exceptions_payload,
    )

    issues = module.validate_governance_principle_coverage(root)

    assert any('unknown tool_backend_id: unknown-backend' in issue for issue in issues)
