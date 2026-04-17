"""Tests for di_effect_tooling.repo.governance_kernel.api."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from copy import deepcopy
from pathlib import Path

import pytest

import di_effect_tooling.repo.governance_kernel.api as module
from di_effect_stdlib.config.loaders.files import write_toml_mapping
from di_effect_tooling.repo.root import repo_root


def _copy_governance_kernel_bootstrap(root: Path) -> None:
    source_root = repo_root() / 'system'
    target_root = root / 'system'
    target_root.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_root / 'kernel.schema.json', target_root / 'kernel.schema.json')
    shutil.copy2(source_root / 'pivots.toml', target_root / 'pivots.toml')
    source_meta_root = repo_root() / '.config' / 'tooling' / 'repo' / 'meta'
    target_meta_root = root / '.config' / 'tooling' / 'repo' / 'meta'
    target_meta_root.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_meta_root / 'principles.toml', target_meta_root / 'principles.toml')
    shutil.copy2(source_meta_root / 'vocabulary.toml', target_meta_root / 'vocabulary.toml')


# ============================================================================
# Tests
# ============================================================================


def test_resolve_claim_prefers_ordered_match_for_overlapping_path() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    resolution = module.resolve_governance_claim(profile, 'tools/mcp/README.md')

    assert resolution['subject_id'] == 'repo.mcp'
    assert set(resolution['matched_subject_ids']) == {'repo.mcp', 'repo.runtime'}
    assert resolution['claim_id'] == 'mcp-assembly'
    assert set(resolution['matched_claim_ids']) == {'mcp-assembly', 'runtime-shells'}
    assert resolution['resolution'] == 'ordered'


def test_resolve_claim_uses_default_for_unclaimed_path() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    resolution = module.resolve_governance_claim(profile, 'pyproject.toml')

    assert resolution['subject_id'] == 'repo.capability'
    assert resolution['matched_subject_ids'] == []
    assert resolution['claim_id'] == 'capability-landscape'
    assert resolution['matched_claim_ids'] == []
    assert resolution['resolution'] == 'default'


def test_resolve_subject_matches_claim_resolution() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    resolution = module.resolve_governance_subject(profile, 'tools/mcp/README.md')

    assert resolution['subject_id'] == 'repo.mcp'
    assert set(resolution['matched_subject_ids']) == {'repo.mcp', 'repo.runtime'}
    assert resolution['claim_id'] == 'mcp-assembly'


def test_normalize_governance_path_reuses_repo_path_kernel() -> None:
    assert module.normalize_governance_path(r'.\tools\mcp\README.md') == 'tools/mcp/README.md'
    assert module.normalize_governance_path('.') == ''


def test_compile_plan_selects_cross_claim_commit_proof_by_path_scope() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(profile, ['packages/demo.py'], stage='commit')

    assert [item['id'] for item in plan['transitions']] == ['transition.commit.repo.capability']
    assert plan['transitions'][0]['reuse_decision'] == 'reuse'
    assert plan['transitions'][0]['compaction_required'] is False
    assert plan['transitions'][0]['verbs'] == ['resolve', 'change', 'prove', 'verify']
    assert [item['id'] for item in plan['subjects']] == ['repo.capability']
    assert [item['id'] for item in plan['claims']] == ['capability-landscape']
    assert plan['claims'][0]['subject_id'] == 'repo.capability'
    assert 'function-preservation' in [item['id'] for item in plan['principles']]
    assert any('repo.capability' in item['governed_subject_ids'] for item in plan['principles'])
    assert [item['id'] for item in plan['proof_sets']] == ['spec-deltas']
    assert plan['summary']['transition_count'] == 1
    assert plan['summary']['subject_count'] == 1
    assert plan['summary']['principle_count'] >= 1
    assert plan['summary']['proof_set_count'] == 1


def test_compile_plan_marks_overlap_resolution_as_extract_transition() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(profile, ['tools/mcp/README.md'], stage='commit')

    assert [item['id'] for item in plan['subjects']] == ['repo.mcp']
    assert [item['id'] for item in plan['transitions']] == ['transition.commit.repo.mcp']
    assert plan['transitions'][0]['reuse_decision'] == 'extract'
    assert plan['transitions'][0]['compaction_required'] is True
    assert 'evolve' in plan['transitions'][0]['verbs']


def test_compile_plan_includes_execution_boundary_for_collaboration_profile_path() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(
        profile,
        ['.config/tooling/agents/profiles/interactive.toml'],
        stage='commit',
    )

    assert [item['id'] for item in plan['claims']] == ['collaboration-runtime']
    assert 'execution-boundary' in [item['id'] for item in plan['proof_sets']]
    assert 'handoff-recovery-contract' not in [item['id'] for item in plan['proof_sets']]


def test_compile_plan_includes_handoff_proof_for_handoff_report_path() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(
        profile,
        ['var/reports/agent_session_handoffs/2026-03-28/index.md'],
        stage='commit',
    )

    assert 'handoff-recovery-contract' in [item['id'] for item in plan['proof_sets']]


def test_compile_plan_includes_provider_contract_proof_for_work_tracking_policy() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(
        profile,
        ['.config/tooling/repo/work_tracking.toml'],
        stage='commit',
    )

    assert [item['id'] for item in plan['claims']] == ['work-control']
    assert [item['id'] for item in plan['proof_sets']] == [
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
    assert [item['id'] for item in plan['proof_sets']] == ['agent-backend-contract']


def test_compile_plan_includes_agent_backend_contract_for_skill_readme() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(profile, ['skills/README.md'], stage='commit')

    assert [item['id'] for item in plan['claims']] == ['collaboration-runtime']
    assert [item['id'] for item in plan['proof_sets']] == ['agent-backend-contract']


def test_compile_plan_includes_agent_backend_contract_for_root_agents_entrypoint() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(profile, ['AGENTS.md'], stage='commit')

    assert [item['id'] for item in plan['claims']] == ['collaboration-runtime']
    assert [item['id'] for item in plan['proof_sets']] == ['agent-backend-contract']


def test_compile_plan_includes_backend_and_doc_proofs_for_coordination_rule() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    plan = module.compile_governance_plan(
        profile,
        ['rules/agents/coordination.md'],
        stage='commit',
    )

    assert [item['id'] for item in plan['claims']] == ['collaboration-runtime']
    assert [item['id'] for item in plan['proof_sets']] == [
        'agent-backend-contract',
        'doc-fast',
    ]


def test_validate_bootstrap_reports_unknown_proof_reference(monkeypatch) -> None:
    root = repo_root()
    profile = deepcopy(module.load_governance_kernel_profile(root))
    profile['subjects']['repo.kernel']['proof_sets'] = ['missing-proof-set']

    monkeypatch.setattr(module, 'load_governance_kernel_profile', lambda _root=None: profile)

    issues = module.validate_governance_kernel_bootstrap(root)

    assert any('unknown proof set: missing-proof-set' in issue for issue in issues)


def test_validate_bootstrap_reports_missing_inscription_truth_anchor(tmp_path: Path) -> None:
    (tmp_path / 'system').mkdir(parents=True, exist_ok=True)
    _copy_governance_kernel_bootstrap(tmp_path)
    write_toml_mapping(
        tmp_path / 'system' / 'inscription_ledger.toml',
        {
            'ledger': {
                'version': 1,
                'created_at': '2026-03-12',
                'status': 'active',
            },
            'inscriptions': [],
        },
    )

    issues = module.validate_governance_kernel_bootstrap(tmp_path)

    assert any('truth.canonical_source is required' in issue for issue in issues)


def test_validate_bootstrap_reports_missing_inscription_proof_reference(tmp_path: Path) -> None:
    (tmp_path / 'system').mkdir(parents=True, exist_ok=True)
    _copy_governance_kernel_bootstrap(tmp_path)
    write_toml_mapping(
        tmp_path / 'system' / 'inscription_ledger.toml',
        {
            'ledger': {
                'version': 1,
                'created_at': '2026-03-12',
                'status': 'active',
            },
            'truth': {
                'canonical_source': 'var/system/chronicle.jsonl',
            },
            'inscriptions': [
                {
                    'id': 'ins:test',
                    'timestamp': '2026-04-14T15:30:00Z',
                    'type': 'milestone',
                    'label': 'Test milestone',
                    'proof_reference': 'task/missing-branch',
                    'digest': 'deadbeef',
                }
            ],
        },
    )

    issues = module.validate_governance_kernel_bootstrap(tmp_path)

    assert any('proof_reference does not exist: task/missing-branch' in issue for issue in issues)


def test_validate_bootstrap_accepts_existing_inscription_proof_reference(tmp_path: Path) -> None:
    (tmp_path / 'system').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'openspec' / 'changes' / 'archive' / '2026-04-14-example').mkdir(
        parents=True,
        exist_ok=True,
    )
    _copy_governance_kernel_bootstrap(tmp_path)
    write_toml_mapping(
        tmp_path / 'system' / 'inscription_ledger.toml',
        {
            'ledger': {
                'version': 1,
                'created_at': '2026-03-12',
                'status': 'active',
            },
            'truth': {
                'canonical_source': 'var/system/chronicle.jsonl',
            },
            'inscriptions': [
                {
                    'id': 'ins:test',
                    'timestamp': '2026-04-14T15:30:00Z',
                    'type': 'milestone',
                    'label': 'Test milestone',
                    'proof_reference': 'openspec/changes/archive/2026-04-14-example',
                    'digest': 'deadbeef',
                }
            ],
        },
    )

    issues = module.validate_governance_kernel_bootstrap(tmp_path)

    assert not any('inscription ledger validation failed' in issue for issue in issues)


def test_load_governance_kernel_profile_requires_pivots_registry(tmp_path: Path) -> None:
    system_root = tmp_path / 'system'
    system_root.mkdir(parents=True, exist_ok=True)
    archive_root = system_root / 'archive'
    archive_root.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        archive_root / 'kernel_registry_bootstrap_snapshot_2026_04_08.toml',
        {'meta': {'version': 1}},
    )

    with pytest.raises(FileNotFoundError):
        module.load_governance_kernel_profile(tmp_path)


def test_load_governance_kernel_profile_emits_subject_only_resolver() -> None:
    profile = module.load_governance_kernel_profile(repo_root())

    assert profile['resolver']['default_subject'] == 'repo.capability'
    assert 'subject_path_order' in profile['resolver']
    assert 'default_claim' not in profile['resolver']
    assert 'path_order' not in profile['resolver']
    assert 'claims' not in profile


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

    assert 'subjects' in graph
    assert any(
        item['id'] == 'repo.capability' and item['claim_id'] == 'capability-landscape'
        for item in graph['subjects']
    )
    assert 'transitions' in graph
    assert any(
        item['id'] == 'transition.commit.repo.capability'
        and item['reuse_decision'] == 'reuse'
        and 'packages/**' in item['owner_surfaces']
        for item in graph['transitions']
    )
    assert 'principles' in graph
    assert any(
        item['id'] == 'capability-landscape' and item['subject_id'] == 'repo.capability'
        for item in graph['claims']
    )
    assert any(item['id'] == 'identity-invariant' for item in graph['principles'])
    assert all('governed_subject_ids' in item for item in graph['principles'])
    assert any(
        item['id'] == 'tool-first.external-backend-adoption'
        and item['subject_id'] == 'repo.policy'
        and item['claim_id'] == 'repoos-governance'
        for item in graph['exceptions']
    )
    assert any(
        relation['from'] == 'identity-invariant' and relation['type'] == 'governs'
        for relation in graph['relationships']
    )
    assert any(
        relation['from'] == 'repo.capability'
        and relation['type'] == 'projects_to'
        and relation['to'] == 'capability-landscape'
        for relation in graph['relationships']
    )
    assert any(
        relation['from'] == 'repo.capability'
        and relation['type'] == 'routes_to'
        and relation['to'] == 'transition.commit.repo.capability'
        for relation in graph['relationships']
    )
    assert any(
        relation['from'] == 'identity-invariant'
        and relation['type'] == 'guards'
        and relation['to'] == 'transition.commit.repo.capability'
        for relation in graph['relationships']
    )


def test_compile_graph_follows_subject_truth_for_projection_and_transition_ids() -> None:
    root = repo_root()
    profile = deepcopy(module.load_governance_kernel_profile(root))
    subject_payload = profile['subjects'].pop('repo.capability')
    profile['subjects']['repo.capability_custom'] = subject_payload
    profile['resolver']['default_subject'] = 'repo.capability_custom'
    profile['resolver']['subject_path_order'] = [
        'repo.capability_custom' if item == 'repo.capability' else item
        for item in profile['resolver']['subject_path_order']
    ]
    exceptions_payload = module.load_governance_kernel_exceptions(root)
    principles_payload = module.load_governance_principles(root, profile=profile)
    for principle in principles_payload['principle']:
        governed_subject_ids = list(principle.get('governed_subject_ids', []))
        if 'repo.capability' in governed_subject_ids:
            principle['governed_subject_ids'] = [
                'repo.capability_custom' if subject_id == 'repo.capability' else subject_id
                for subject_id in governed_subject_ids
            ]

    graph = module.compile_governance_graph(
        profile,
        exceptions_payload,
        principles_payload=principles_payload,
    )

    assert any(item['id'] == 'repo.capability_custom' for item in graph['subjects'])
    assert any(
        item['id'] == 'capability-landscape' and item['subject_id'] == 'repo.capability_custom'
        for item in graph['claims']
    )
    assert any(
        item['id'] == 'transition.commit.repo.capability_custom' for item in graph['transitions']
    )
    assert any(
        'repo.capability_custom' in item['governed_subject_ids'] for item in graph['principles']
    )


def test_validate_bootstrap_reports_subject_claim_projection_drift(monkeypatch) -> None:
    root = repo_root()
    profile = deepcopy(module.load_governance_kernel_profile(root))
    profile['claims'] = module._claims_payload(profile)
    profile['subjects']['repo.capability']['description'] = 'Subject-native description'

    monkeypatch.setattr(module, 'load_governance_kernel_profile', lambda _root=None: profile)

    issues = module.validate_governance_kernel_bootstrap(root)

    assert any(
        'subject repo.capability diverges from claim capability-landscape for description.' in issue
        for issue in issues
    )


def test_validate_bootstrap_requires_exception_subject_id(monkeypatch) -> None:
    root = repo_root()
    exceptions_payload = deepcopy(module.load_governance_kernel_exceptions(root))
    exceptions_payload['entries'] = [
        {
            'id': 'tool-first.legacy-claim-only',
            'active': True,
            'claim_id': 'repoos-governance',
            'principle_ids': ['tool-first'],
            'tool_backend_ids': ['semgrep'],
            'owner': 'architecture-committee',
            'reason': 'Legacy regression fixture.',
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

    issues = module.validate_governance_kernel_bootstrap(root)

    assert any(
        'exception entry tool-first.legacy-claim-only must declare subject_id.' in issue
        for issue in issues
    )


def test_validate_bootstrap_reports_exception_subject_claim_projection_drift(monkeypatch) -> None:
    root = repo_root()
    exceptions_payload = deepcopy(module.load_governance_kernel_exceptions(root))
    exceptions_payload['entries'] = [
        {
            'id': 'tool-first.bad-subject-claim-projection',
            'active': True,
            'subject_id': 'repo.policy',
            'claim_id': 'capability-landscape',
            'principle_ids': ['tool-first'],
            'tool_backend_ids': ['semgrep'],
            'owner': 'architecture-committee',
            'reason': 'Regression fixture for stale compatibility projection.',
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

    issues = module.validate_governance_kernel_bootstrap(root)

    assert any(
        (
            'exception entry tool-first.bad-subject-claim-projection claim_id diverges from '
            'subject_id repo.policy: expected repoos-governance, found capability-landscape'
        )
        in issue
        for issue in issues
    )


def test_validate_principle_coverage_reports_uncovered_required_claim(monkeypatch) -> None:
    root = repo_root()
    principles_payload = deepcopy(module.load_governance_principles(root))
    for principle in principles_payload['principle']:
        if 'repo.capability' in principle.get('governed_subject_ids', []):
            principle['governed_subject_ids'] = [
                subject_id
                for subject_id in principle['governed_subject_ids']
                if subject_id != 'repo.capability'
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
            'subject_id': 'repo.policy',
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


def test_validate_principle_coverage_reports_uncovered_required_subject(monkeypatch) -> None:
    root = repo_root()
    principles_payload = deepcopy(module.load_governance_principles(root))
    coverage = principles_payload.setdefault('coverage', {})
    coverage['required_subject_ids'] = ['repo.capability']
    for principle in principles_payload['principle']:
        if 'repo.capability' in principle.get('governed_subject_ids', []):
            principle['governed_subject_ids'] = [
                subject_id
                for subject_id in principle['governed_subject_ids']
                if subject_id != 'repo.capability'
            ]

    monkeypatch.setattr(
        module,
        'load_governance_principles',
        lambda _root=None, profile=None: principles_payload,
    )

    issues = module.validate_governance_principle_coverage(root)

    assert any('required subject is not covered: repo.capability' in issue for issue in issues)


def test_validate_principle_coverage_uses_profile_subject_ids(monkeypatch) -> None:
    root = repo_root()
    profile = deepcopy(module.load_governance_kernel_profile(root))
    subject_payload = profile['subjects'].pop('repo.capability')
    profile['subjects']['repo.capability_custom'] = subject_payload
    profile['resolver']['default_subject'] = 'repo.capability_custom'
    profile['resolver']['subject_path_order'] = [
        'repo.capability_custom' if item == 'repo.capability' else item
        for item in profile['resolver']['subject_path_order']
    ]
    principles_payload = deepcopy(module.load_governance_principles(root, profile=profile))
    coverage = principles_payload.setdefault('coverage', {})
    coverage['required_subject_ids'] = ['repo.capability_custom']
    for principle in principles_payload['principle']:
        governed_subject_ids = list(principle.get('governed_subject_ids', []))
        if 'repo.capability' in governed_subject_ids:
            principle['governed_subject_ids'] = [
                'repo.capability_custom' if subject_id == 'repo.capability' else subject_id
                for subject_id in governed_subject_ids
            ]

    monkeypatch.setattr(module, 'load_governance_kernel_profile', lambda _root=None: profile)
    monkeypatch.setattr(
        module,
        'load_governance_principles',
        lambda _root=None, profile=None: principles_payload,
    )

    issues = module.validate_governance_principle_coverage(root)

    assert not any('unknown required subject: repo.capability_custom' in issue for issue in issues)
    assert not any(
        'required subject is not covered: repo.capability_custom' in issue for issue in issues
    )


def test_validate_principle_registry_reports_stale_claim_projection(monkeypatch) -> None:
    root = repo_root()
    principles_payload = deepcopy(module.load_governance_principles(root))
    for principle in principles_payload['principle']:
        if principle['id'] == 'function-preservation':
            principle['governed_claims'] = ['repoos-governance']

    monkeypatch.setattr(
        module,
        'load_governance_principles',
        lambda _root=None, profile=None: principles_payload,
    )

    issues = module.validate_governance_principle_registry(root)

    assert any(
        'principle function-preservation governed_claims diverge from governed_subject_ids.'
        in issue
        for issue in issues
    )
