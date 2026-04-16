"""Tests for scripts.run.run_universal_gate."""

# ============================================================================
# Imports
# ============================================================================

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List

from scripts.run import run_universal_gate as module
from tests._json import load_json_mapping_file
from tests._json import load_jsonl_documents

# ============================================================================
# Helpers
# ============================================================================


def _run_plan_for(*, tmp_path: Path, monkeypatch, paths: List[Path]) -> Dict[str, object]:
    plan_path = tmp_path / 'plan.json'
    chronicle_path = tmp_path / 'chronicle.jsonl'
    args = SimpleNamespace(
        paths=paths,
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        chronicle_jsonl=str(chronicle_path),
        execute=False,
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    return load_json_mapping_file(plan_path)


# ============================================================================
# Tests
# ============================================================================


def test_chronicle_anchor_files_exist() -> None:
    root = module.repo_root()

    assert (root / module.CHRONICLE_TAO_REF).is_file()
    assert (root / 'system' / 'inscription_ledger.toml').is_file()


def test_run_writes_plan_and_chronicle(tmp_path: Path, monkeypatch) -> None:
    captured = []
    legacy_field = 'legacy' + '_type'
    plan_path = tmp_path / 'plan.json'
    chronicle_path = tmp_path / 'chronicle.jsonl'
    args = SimpleNamespace(
        paths=[Path('packages/demo.py')],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        chronicle_jsonl=str(chronicle_path),
        source='hook_pre_commit',
        execute=False,
    )
    monkeypatch.setattr(module, 'emit_line', captured.append)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    payload = load_json_mapping_file(plan_path)
    chronicle_entries = load_jsonl_documents(chronicle_path)
    assert payload['stage'] == 'commit'
    assert [item['id'] for item in payload['transitions']] == ['transition.commit.repo.capability']
    assert payload['transitions'][0]['reuse_decision'] == 'reuse'
    assert payload['summary']['transition_count'] == 1
    assert 'function-preservation' in [item['id'] for item in payload['principles']]
    assert [item['id'] for item in payload['proof_sets']] == ['spec-deltas']
    assert len(chronicle_entries) == 2
    assert chronicle_entries[0]['type'] == 'kernel.chronicle'
    assert chronicle_entries[0]['entry_kind'] == 'plan'
    assert chronicle_entries[0]['transition_ids'] == ['transition.commit.repo.capability']
    assert chronicle_entries[0]['transition_reuse_decisions'] == ['reuse']
    assert chronicle_entries[0]['transition_verbs'] == ['resolve', 'change', 'prove', 'verify']
    assert chronicle_entries[0]['recommended_lane'] == ''
    assert chronicle_entries[0]['kernel_compaction_frontload'] is False
    assert chronicle_entries[0]['compaction_required'] is False
    assert chronicle_entries[0]['subject_ids'] == ['repo.capability']
    assert chronicle_entries[0]['pivot_ids'] == ['repo.capability']
    assert chronicle_entries[0]['measure_ids'] == ['spec-deltas']
    assert chronicle_entries[0]['proof_set_ids'] == ['spec-deltas']
    assert chronicle_entries[0]['projection_ids'] == []
    assert chronicle_entries[0]['construction_set_ids'] == []
    assert chronicle_entries[0]['transitions'][0]['id'] == 'transition.commit.repo.capability'
    assert chronicle_entries[0]['source'] == 'hook_pre_commit'
    assert chronicle_entries[0]['tao_ref'] == 'system/tao.md'
    assert chronicle_entries[0]['escape_distance'] == 0
    assert legacy_field not in chronicle_entries[0]
    assert chronicle_entries[1]['entry_kind'] == 'run'
    assert chronicle_entries[1]['judgment'] == 'success'
    assert chronicle_entries[1]['transition_ids'] == ['transition.commit.repo.capability']
    assert chronicle_entries[1]['transition_count'] == 1
    assert chronicle_entries[1]['recommended_lane'] == ''
    assert chronicle_entries[1]['kernel_compaction_frontload'] is False
    assert chronicle_entries[1]['subject_ids'] == ['repo.capability']
    assert 'function-preservation' in chronicle_entries[1]['principle_ids']
    assert chronicle_entries[1]['proof_set_ids'] == ['spec-deltas']
    assert chronicle_entries[1]['inscription_refs'] == ['packages/demo.py']
    assert chronicle_entries[1]['returned_to_deep'] is False
    assert chronicle_entries[1]['escape_distance'] == 0
    assert legacy_field not in chronicle_entries[1]
    assert captured[0] == 'Universal gate observe plan compiled.'
    assert captured[4] == 'Transitions: transition.commit.repo.capability'
    assert captured[5] == 'Subjects: repo.capability'
    assert captured[6] == 'Claims: capability-landscape'


def test_run_uses_chronicle_jsonl_on_args_namespace(tmp_path: Path, monkeypatch) -> None:
    plan_path = tmp_path / 'plan.json'
    chronicle_path = tmp_path / 'chronicle.jsonl'
    args = SimpleNamespace(
        paths=[Path('packages/demo.py')],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        chronicle_jsonl=str(chronicle_path),
        source='hook_pre_commit',
        execute=False,
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    assert chronicle_path.is_file()
    entries = load_jsonl_documents(chronicle_path)
    assert entries[0]['type'] == 'kernel.chronicle'
    assert entries[0]['entry_kind'] == 'plan'
    assert entries[1]['type'] == 'kernel.chronicle'
    assert entries[1]['entry_kind'] == 'run'


def test_run_uses_profile_chronicle_path_when_override_is_unset(
    tmp_path: Path, monkeypatch
) -> None:
    plan_path = tmp_path / 'plan.json'
    chronicle_path = tmp_path / 'profile-chronicle.jsonl'
    profile = deepcopy(module.load_governance_kernel_profile(module.repo_root()))
    profile['compiler']['plan_json'] = str(plan_path)
    profile['compiler']['chronicle_jsonl'] = str(chronicle_path)
    args = SimpleNamespace(
        paths=[Path('packages/demo.py')],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=None,
        source='hook_pre_commit',
        execute=False,
    )
    monkeypatch.setattr(module, 'load_governance_kernel_profile', lambda _root: profile)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    assert plan_path.is_file()
    assert chronicle_path.is_file()
    entries = load_jsonl_documents(chronicle_path)
    assert entries[0]['type'] == 'kernel.chronicle'
    assert entries[0]['entry_kind'] == 'plan'
    assert entries[1]['type'] == 'kernel.chronicle'
    assert entries[1]['entry_kind'] == 'run'


def test_run_uses_shared_chronicle_path_for_default_output_in_linked_worktree(
    tmp_path: Path, monkeypatch
) -> None:
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-task-task-1'
    primary.mkdir(parents=True, exist_ok=True)
    linked.mkdir(parents=True, exist_ok=True)
    plan_path = linked / 'plan.json'
    chronicle_path = primary / 'var' / 'system' / 'chronicle.jsonl'
    profile = deepcopy(module.load_governance_kernel_profile(module.repo_root()))
    profile['compiler']['plan_json'] = str(plan_path)
    profile['compiler'].pop('chronicle_jsonl', None)
    args = SimpleNamespace(
        paths=[Path('packages/demo.py')],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=None,
        chronicle_jsonl=None,
        source='hook_pre_commit',
        execute=False,
    )
    monkeypatch.setattr(module, 'repo_root', lambda: linked)
    monkeypatch.setattr(module, 'load_governance_kernel_profile', lambda _root: profile)
    monkeypatch.setattr(module, 'resolve_shared_chronicle_file', lambda _root: chronicle_path)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    assert plan_path.is_file()
    assert chronicle_path.is_file()
    assert not (linked / 'var' / 'system' / 'chronicle.jsonl').exists()
    entries = load_jsonl_documents(chronicle_path)
    assert entries[0]['entry_kind'] == 'plan'
    assert entries[1]['entry_kind'] == 'run'


def test_run_uses_git_changed_files_when_no_paths(tmp_path: Path, monkeypatch) -> None:
    plan_path = tmp_path / 'plan.json'
    chronicle_path = tmp_path / 'chronicle.jsonl'
    args = SimpleNamespace(
        paths=[],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        chronicle_jsonl=str(chronicle_path),
        source='hook_pre_commit',
        execute=False,
    )
    monkeypatch.setattr(
        module, 'git_changed_files', lambda *_args, **_kwargs: ['system/pivots.toml']
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    payload = load_json_mapping_file(plan_path)
    assert [item['id'] for item in payload['proof_sets']] == [
        'kernel-bootstrap-validate',
        'principle-coverage-validate',
        'principle-registry-validate',
    ]


def test_run_excludes_handoff_proof_for_generic_proof_fabric_script(
    tmp_path: Path, monkeypatch
) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('scripts/checks/check_work_tracking_control_plane_lock.py')],
    )

    assert [item['id'] for item in payload['pivots']] == ['repo.proof']
    assert 'handoff-recovery-contract' not in [item['id'] for item in payload['proof_sets']]


def test_run_includes_work_tracking_provider_contract_for_policy_config(
    tmp_path: Path, monkeypatch
) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('.config/tooling/repo/work_tracking.toml')],
    )

    assert [item['id'] for item in payload['pivots']] == ['repo.work']
    assert [item['id'] for item in payload['proof_sets']] == [
        'work-tracking-provider-contract',
        'work-tracking-static',
    ]


def test_run_includes_provider_contract_proof_for_work_tracking_policy(
    tmp_path: Path, monkeypatch
) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('.config/tooling/repo/work_tracking.toml')],
    )

    assert [item['id'] for item in payload['subjects']] == ['repo.work']
    assert [item['id'] for item in payload['claims']] == ['work-control']
    assert payload['claims'][0]['subject_id'] == 'repo.work'
    assert [item['id'] for item in payload['proof_sets']] == [
        'work-tracking-provider-contract',
        'work-tracking-static',
    ]


def test_run_includes_execution_boundary_for_interactive_profile(
    tmp_path: Path, monkeypatch
) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('.config/tooling/agents/profiles/interactive.toml')],
    )

    assert [item['id'] for item in payload['pivots']] == ['repo.collaboration']
    assert 'execution-boundary' in [item['id'] for item in payload['proof_sets']]
    assert 'handoff-recovery-contract' not in [item['id'] for item in payload['proof_sets']]


def test_run_includes_agent_backend_contract_for_skill_interface(
    tmp_path: Path, monkeypatch
) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('skills/openspec-propose/agents/interface.yaml')],
    )

    assert [item['id'] for item in payload['pivots']] == ['repo.collaboration']
    assert [item['id'] for item in payload['proof_sets']] == ['agent-backend-contract']


def test_run_includes_agent_backend_contract_for_skill_readme(tmp_path: Path, monkeypatch) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('skills/README.md')],
    )

    assert [item['id'] for item in payload['pivots']] == ['repo.collaboration']
    assert [item['id'] for item in payload['proof_sets']] == ['agent-backend-contract']


def test_run_includes_agent_backend_contract_for_agents_root(tmp_path: Path, monkeypatch) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('AGENTS.md')],
    )

    assert [item['id'] for item in payload['pivots']] == ['repo.collaboration']
    assert [item['id'] for item in payload['proof_sets']] == ['agent-backend-contract']


def test_run_includes_backend_and_doc_proofs_for_coordination_rule(
    tmp_path: Path, monkeypatch
) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('rules/agents/coordination.md')],
    )

    assert [item['id'] for item in payload['pivots']] == ['repo.collaboration']
    assert [item['id'] for item in payload['proof_sets']] == [
        'agent-backend-contract',
        'doc-fast',
    ]


def test_run_includes_handoff_proof_for_handoff_checker(tmp_path: Path, monkeypatch) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('scripts/checks/check_handoff_recovery_contract.py')],
    )

    assert [item['id'] for item in payload['pivots']] == ['repo.proof']
    assert 'handoff-recovery-contract' in [item['id'] for item in payload['proof_sets']]


def test_run_writes_failure_chronicle_when_changed_paths_unavailable(
    tmp_path: Path, monkeypatch
) -> None:
    plan_path = tmp_path / 'plan.json'
    chronicle_path = tmp_path / 'chronicle.jsonl'
    args = SimpleNamespace(
        paths=[],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        chronicle_jsonl=str(chronicle_path),
        source='ci_pipeline',
        execute=False,
    )
    monkeypatch.setattr(module, 'git_changed_files', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(args)  # noqa: SLF001

    chronicle_entries = load_jsonl_documents(chronicle_path)

    assert code == 1
    assert len(chronicle_entries) == 1
    assert chronicle_entries[0]['entry_kind'] == 'run'
    assert chronicle_entries[0]['judgment'] == 'failed'
    assert chronicle_entries[0]['source'] == 'ci_pipeline'
    assert chronicle_entries[0]['inscription_refs'] == []
    assert chronicle_entries[0]['returned_to_deep'] is True
    assert chronicle_entries[0]['escape_distance'] == 3
    assert chronicle_entries[0]['notes'] == 'reason=changed_path_resolution_failed'


def test_run_execute_invokes_selected_proof_commands(tmp_path: Path, monkeypatch) -> None:
    captured = []
    plan_path = tmp_path / 'plan.json'
    chronicle_path = tmp_path / 'chronicle.jsonl'
    args = SimpleNamespace(
        paths=[Path('system/pivots.toml')],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        chronicle_jsonl=str(chronicle_path),
        source='manual_cli',
        execute=True,
    )
    calls = []

    class DummyResult:
        def __init__(self, returncode: int) -> None:
            self.returncode = returncode

    def fake_run_command(command, *, cwd, env=None):  # noqa: ANN001
        calls.append((list(command), cwd, dict(env or {})))
        return DummyResult(returncode=0)

    monkeypatch.setattr(module, 'run_command', fake_run_command)
    monkeypatch.setattr(module, 'emit_line', captured.append)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    payload = load_json_mapping_file(plan_path)
    chronicle_entries = load_jsonl_documents(chronicle_path)
    assert payload['mode'] == 'execute'
    assert [call[:2] for call in calls] == [
        (
            ['python', '-m', 'scripts.checks.check_governance_kernel_bootstrap'],
            module.repo_root(),
        ),
        (
            ['python', '-m', 'scripts.checks.check_principle_coverage'],
            module.repo_root(),
        ),
        (
            ['python', '-m', 'scripts.checks.check_principle_registry'],
            module.repo_root(),
        ),
    ]
    manifest_path = Path(calls[0][2]['DI_EFFECT_CHANGED_FILES_MANIFEST'])
    assert manifest_path.is_file()
    assert manifest_path.read_text(encoding='utf-8').splitlines() == ['system/pivots.toml']
    assert all(call[2]['DI_EFFECT_CHANGED_FILES_MANIFEST'] == str(manifest_path) for call in calls)
    assert [item['entry_kind'] for item in chronicle_entries] == [
        'plan',
        'proof',
        'proof',
        'proof',
        'run',
    ]
    assert chronicle_entries[0]['transition_ids'] == ['transition.commit.repo.kernel']
    assert chronicle_entries[0]['proof_set_ids'] == [
        'kernel-bootstrap-validate',
        'principle-coverage-validate',
        'principle-registry-validate',
    ]
    assert chronicle_entries[1]['transition_ids'] == ['transition.commit.repo.kernel']
    assert chronicle_entries[1]['measure_ids'] == ['kernel-bootstrap-validate']
    assert chronicle_entries[1]['inscription_refs'] == [
        'python -m scripts.checks.check_governance_kernel_bootstrap'
    ]
    assert chronicle_entries[1]['escape_distance'] == 0
    assert chronicle_entries[4]['judgment'] == 'success'
    assert chronicle_entries[4]['transition_ids'] == ['transition.commit.repo.kernel']
    assert chronicle_entries[4]['transition_count'] == 1
    assert chronicle_entries[4]['proof_set_ids'] == [
        'kernel-bootstrap-validate',
        'principle-coverage-validate',
        'principle-registry-validate',
    ]
    assert chronicle_entries[4]['inscription_refs'] == ['system/pivots.toml']
    assert chronicle_entries[4]['escape_distance'] == 0
    assert (
        captured[0]
        == 'Executing proof set kernel-bootstrap-validate: python -m scripts.checks.check_governance_kernel_bootstrap'
    )
    assert (
        captured[1]
        == 'Executing proof set principle-coverage-validate: python -m scripts.checks.check_principle_coverage'
    )
    assert (
        captured[2]
        == 'Executing proof set principle-registry-validate: python -m scripts.checks.check_principle_registry'
    )
    assert captured[3] == 'Universal gate execute plan compiled.'


def test_run_execute_fails_fast_on_first_proof_error(tmp_path: Path, monkeypatch) -> None:
    captured = []
    plan_path = tmp_path / 'plan.json'
    chronicle_path = tmp_path / 'chronicle.jsonl'
    args = SimpleNamespace(
        paths=[Path('system/pivots.toml')],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        chronicle_jsonl=str(chronicle_path),
        source='manual_cli',
        execute=True,
    )

    class DummyResult:
        def __init__(self, returncode: int) -> None:
            self.returncode = returncode

    monkeypatch.setattr(
        module,
        'run_command',
        lambda *_args, **_kwargs: DummyResult(returncode=7),
    )
    monkeypatch.setattr(module, 'emit_line', captured.append)

    code = module._run(args)  # noqa: SLF001

    chronicle_entries = load_jsonl_documents(chronicle_path)

    assert code == 7
    assert [item['entry_kind'] for item in chronicle_entries] == ['plan', 'proof', 'run']
    assert chronicle_entries[0]['transition_ids'] == ['transition.commit.repo.kernel']
    assert chronicle_entries[1]['judgment'] == 'failed'
    assert chronicle_entries[1]['transition_ids'] == ['transition.commit.repo.kernel']
    assert chronicle_entries[1]['measure_ids'] == ['kernel-bootstrap-validate']
    assert chronicle_entries[1]['escape_distance'] == 3
    assert chronicle_entries[2]['judgment'] == 'failed'
    assert chronicle_entries[2]['transition_ids'] == ['transition.commit.repo.kernel']
    assert chronicle_entries[2]['transition_count'] == 1
    assert chronicle_entries[2]['returned_to_deep'] is True
    assert chronicle_entries[2]['escape_distance'] == 3
    assert 'reason=proof_command_failed' in chronicle_entries[2]['notes']
    assert 'proof_set=kernel-bootstrap-validate' in chronicle_entries[2]['notes']
    assert captured[-1].startswith(
        'Universal gate proof execution failed: proof_set=kernel-bootstrap-validate'
    )
