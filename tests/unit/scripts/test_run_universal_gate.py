"""Tests for scripts.run.run_universal_gate."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List

from scripts.run import run_universal_gate as module

# ============================================================================
# Helpers
# ============================================================================


def _run_plan_for(*, tmp_path: Path, monkeypatch, paths: List[Path]) -> Dict[str, object]:
    plan_path = tmp_path / 'plan.json'
    telemetry_path = tmp_path / 'telemetry.jsonl'
    args = SimpleNamespace(
        paths=paths,
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        telemetry_jsonl=str(telemetry_path),
        execute=False,
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    return json.loads(plan_path.read_text(encoding='utf-8'))


# ============================================================================
# Tests
# ============================================================================


def test_run_writes_plan_and_telemetry(tmp_path: Path, monkeypatch) -> None:
    captured = []
    plan_path = tmp_path / 'plan.json'
    telemetry_path = tmp_path / 'telemetry.jsonl'
    args = SimpleNamespace(
        paths=[Path('packages/demo.py')],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        telemetry_jsonl=str(telemetry_path),
        source='hook_pre_commit',
        execute=False,
    )
    monkeypatch.setattr(module, 'emit_line', captured.append)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    payload = json.loads(plan_path.read_text(encoding='utf-8'))
    telemetry = [
        json.loads(line) for line in telemetry_path.read_text(encoding='utf-8').splitlines()
    ]
    assert payload['stage'] == 'commit'
    assert 'function-preservation' in [item['id'] for item in payload['principles']]
    assert [item['id'] for item in payload['proofSets']] == ['spec-deltas']
    assert telemetry[0]['type'] == 'universal_gate.plan'
    assert 'function-preservation' in telemetry[0]['principleIds']
    assert telemetry[0]['proofSetIds'] == ['spec-deltas']
    assert telemetry[0]['source'] == 'hook_pre_commit'
    assert telemetry[1]['type'] == 'universal_gate.run'
    assert telemetry[1]['mode'] == 'observe'
    assert telemetry[1]['status'] == 'success'
    assert telemetry[1]['principleCount'] >= 1
    assert telemetry[1]['source'] == 'hook_pre_commit'
    assert captured[0] == 'Universal gate observe plan compiled.'


def test_run_accepts_chronicle_jsonl_alias_on_args_namespace(tmp_path: Path, monkeypatch) -> None:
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
    entries = [json.loads(line) for line in chronicle_path.read_text(encoding='utf-8').splitlines()]
    assert entries[0]['type'] == 'universal_gate.plan'
    assert entries[1]['type'] == 'universal_gate.run'


def test_run_uses_profile_chronicle_path_when_telemetry_path_is_unset(
    tmp_path: Path, monkeypatch
) -> None:
    plan_path = tmp_path / 'plan.json'
    chronicle_path = tmp_path / 'profile-chronicle.jsonl'
    profile = json.loads(json.dumps(module.load_governance_kernel_profile(module.repo_root())))
    profile['compiler']['plan_json'] = str(plan_path)
    profile['compiler'].pop('telemetry_jsonl', None)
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
    entries = [json.loads(line) for line in chronicle_path.read_text(encoding='utf-8').splitlines()]
    assert entries[0]['type'] == 'universal_gate.plan'
    assert entries[1]['type'] == 'universal_gate.run'


def test_run_uses_git_changed_files_when_no_paths(tmp_path: Path, monkeypatch) -> None:
    plan_path = tmp_path / 'plan.json'
    telemetry_path = tmp_path / 'telemetry.jsonl'
    args = SimpleNamespace(
        paths=[],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        telemetry_jsonl=str(telemetry_path),
        source='hook_pre_commit',
        execute=False,
    )
    monkeypatch.setattr(
        module, 'git_changed_files', lambda *_args, **_kwargs: ['system/profile.toml']
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    payload = json.loads(plan_path.read_text(encoding='utf-8'))
    assert [item['id'] for item in payload['proofSets']] == [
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

    assert [item['id'] for item in payload['claims']] == ['proof-fabric']
    assert 'handoff-recovery-contract' not in [item['id'] for item in payload['proofSets']]


def test_run_includes_provider_contract_proof_for_work_tracking_policy(
    tmp_path: Path, monkeypatch
) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('.config/tooling/repo/work_tracking.toml')],
    )

    assert [item['id'] for item in payload['claims']] == ['work-control']
    assert [item['id'] for item in payload['proofSets']] == [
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

    assert [item['id'] for item in payload['claims']] == ['collaboration-runtime']
    assert 'execution-boundary' in [item['id'] for item in payload['proofSets']]
    assert 'handoff-recovery-contract' not in [item['id'] for item in payload['proofSets']]


def test_run_includes_agent_backend_contract_for_skill_interface(
    tmp_path: Path, monkeypatch
) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('skills/openspec-propose/agents/interface.yaml')],
    )

    assert [item['id'] for item in payload['claims']] == ['collaboration-runtime']
    assert [item['id'] for item in payload['proofSets']] == ['agent-backend-contract']


def test_run_includes_agent_backend_contract_for_skill_readme(tmp_path: Path, monkeypatch) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('skills/README.md')],
    )

    assert [item['id'] for item in payload['claims']] == ['collaboration-runtime']
    assert [item['id'] for item in payload['proofSets']] == ['agent-backend-contract']


def test_run_includes_agent_backend_contract_for_agents_root(tmp_path: Path, monkeypatch) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('AGENTS.md')],
    )

    assert [item['id'] for item in payload['claims']] == ['collaboration-runtime']
    assert [item['id'] for item in payload['proofSets']] == ['agent-backend-contract']


def test_run_includes_backend_and_doc_proofs_for_coordination_rule(
    tmp_path: Path, monkeypatch
) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('rules/agents/coordination.md')],
    )

    assert [item['id'] for item in payload['claims']] == ['collaboration-runtime']
    assert [item['id'] for item in payload['proofSets']] == [
        'agent-backend-contract',
        'doc-fast',
    ]


def test_run_includes_handoff_proof_for_handoff_checker(tmp_path: Path, monkeypatch) -> None:
    payload = _run_plan_for(
        tmp_path=tmp_path,
        monkeypatch=monkeypatch,
        paths=[Path('scripts/checks/check_handoff_recovery_contract.py')],
    )

    assert [item['id'] for item in payload['claims']] == ['proof-fabric']
    assert 'handoff-recovery-contract' in [item['id'] for item in payload['proofSets']]


def test_run_writes_failure_telemetry_when_changed_paths_unavailable(
    tmp_path: Path, monkeypatch
) -> None:
    plan_path = tmp_path / 'plan.json'
    telemetry_path = tmp_path / 'telemetry.jsonl'
    args = SimpleNamespace(
        paths=[],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        telemetry_jsonl=str(telemetry_path),
        source='ci_pipeline',
        execute=False,
    )
    monkeypatch.setattr(module, 'git_changed_files', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(args)  # noqa: SLF001

    telemetry = [
        json.loads(line) for line in telemetry_path.read_text(encoding='utf-8').splitlines()
    ]

    assert code == 1
    assert len(telemetry) == 1
    assert telemetry[0]['type'] == 'universal_gate.run'
    assert telemetry[0]['mode'] == 'observe'
    assert telemetry[0]['status'] == 'failed'
    assert telemetry[0]['reason'] == 'changed_path_resolution_failed'
    assert telemetry[0]['source'] == 'ci_pipeline'


def test_run_execute_invokes_selected_proof_commands(tmp_path: Path, monkeypatch) -> None:
    captured = []
    plan_path = tmp_path / 'plan.json'
    telemetry_path = tmp_path / 'telemetry.jsonl'
    args = SimpleNamespace(
        paths=[Path('system/profile.toml')],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        telemetry_jsonl=str(telemetry_path),
        source='manual_cli',
        execute=True,
    )
    calls = []

    class DummyResult:
        def __init__(self, returncode: int) -> None:
            self.returncode = returncode

    def fake_run_command(command, *, cwd):  # noqa: ANN001
        calls.append((list(command), cwd))
        return DummyResult(returncode=0)

    monkeypatch.setattr(module, 'run_command', fake_run_command)
    monkeypatch.setattr(module, 'emit_line', captured.append)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    payload = json.loads(plan_path.read_text(encoding='utf-8'))
    telemetry = [
        json.loads(line) for line in telemetry_path.read_text(encoding='utf-8').splitlines()
    ]
    assert payload['mode'] == 'execute'
    assert calls == [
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
    assert telemetry[0]['type'] == 'universal_gate.plan'
    assert telemetry[0]['mode'] == 'execute'
    assert telemetry[1]['type'] == 'universal_gate.proof'
    assert telemetry[1]['proofSetId'] == 'kernel-bootstrap-validate'
    assert telemetry[1]['status'] == 'success'
    assert telemetry[2]['type'] == 'universal_gate.proof'
    assert telemetry[2]['proofSetId'] == 'principle-coverage-validate'
    assert telemetry[2]['status'] == 'success'
    assert telemetry[3]['type'] == 'universal_gate.proof'
    assert telemetry[3]['proofSetId'] == 'principle-registry-validate'
    assert telemetry[3]['status'] == 'success'
    assert telemetry[4]['type'] == 'universal_gate.run'
    assert telemetry[4]['mode'] == 'execute'
    assert telemetry[4]['status'] == 'success'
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
    telemetry_path = tmp_path / 'telemetry.jsonl'
    args = SimpleNamespace(
        paths=[Path('system/profile.toml')],
        stage='commit',
        base=None,
        head=None,
        all_paths=False,
        plan_json=str(plan_path),
        telemetry_jsonl=str(telemetry_path),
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

    telemetry = [
        json.loads(line) for line in telemetry_path.read_text(encoding='utf-8').splitlines()
    ]

    assert code == 7
    assert telemetry[1]['type'] == 'universal_gate.proof'
    assert telemetry[1]['status'] == 'failed'
    assert telemetry[1]['returnCode'] == 7
    assert telemetry[2]['type'] == 'universal_gate.run'
    assert telemetry[2]['status'] == 'failed'
    assert telemetry[2]['reason'] == 'proof_command_failed'
    assert 'proof_set=kernel-bootstrap-validate' in telemetry[2]['detail']
    assert captured[-1].startswith(
        'Universal gate proof execution failed: proof_set=kernel-bootstrap-validate'
    )
