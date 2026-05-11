"""Tests for evidence.session."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import pytest

import di_effect_tooling.evidence.session as mod
import di_effect_tooling.process.control_plane_env as control_plane_env
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write_activation_manifests(tmp_path: Path) -> object:
    governance_manifest = tmp_path / 'var' / 'tmp' / 'governance.json'
    active_skill_manifest = tmp_path / 'var' / 'tmp' / 'skills.json'
    write_json_mapping_file(
        governance_manifest,
        {
            'schema_version': 1,
            'paths': ['packages/demo.py'],
            'activation': {
                'paths': ['packages/demo.py'],
                'skills': [
                    {
                        'name': 'kernel-convergence',
                        'pre_reads': ['rules/agents/agents.md'],
                        'during_rules': ['keep agents aligned'],
                        'post_checks': ['pytest'],
                        'broadcast_targets': ['build'],
                        'closure_artifacts': ['validation evidence'],
                    }
                ],
                'summary': {
                    'skill_count': 1,
                    'unmatched_path_count': 0,
                },
            },
        },
        ensure_parent=True,
    )
    write_json_mapping_file(
        active_skill_manifest,
        {
            'schema_version': 1,
            'policy_path': '.config/tooling/repo/skill_activation_contracts.toml',
            'policy_meta': {
                'version': 1,
                'owner': 'architecture-committee',
                'updated': '2026-04-23',
            },
            'paths': ['packages/demo.py'],
            'skills': [
                {
                    'name': 'kernel-convergence',
                    'priority': 10,
                    'matched_paths': ['packages/demo.py'],
                    'intent_tokens': ['kernel'],
                    'pre_reads': ['rules/agents/agents.md'],
                    'during_rules': ['keep agents aligned'],
                    'post_checks': ['pytest'],
                    'broadcast_targets': ['build'],
                    'closure_artifacts': ['validation evidence'],
                }
            ],
            'unmatched_paths': [],
            'summary': {
                'path_count': 1,
                'skill_count': 1,
                'matched_path_count': 1,
                'unmatched_path_count': 0,
                'pre_read_count': 1,
                'during_rule_count': 1,
                'post_check_count': 1,
                'broadcast_target_count': 1,
                'closure_artifact_count': 1,
            },
        },
        ensure_parent=True,
    )
    return governance_manifest, active_skill_manifest


# ============================================================================
# Tests
# ============================================================================


def test_safe_json_primitives() -> None:
    assert mod.safe_json(None) is None
    assert mod.safe_json('hello') == 'hello'
    assert mod.safe_json(42) == 42
    assert mod.safe_json(3.14) == 3.14
    assert mod.safe_json(True) is True


def test_safe_json_mapping() -> None:
    result = mod.safe_json({'a': 1, 'b': [2, 3]})
    assert result == {'a': 1, 'b': [2, 3]}


def test_safe_json_iterable() -> None:
    result = mod.safe_json([1, 'two', None])
    assert result == [1, 'two', None]


def test_safe_json_non_serializable() -> None:
    result = mod.safe_json(Path('/tmp'))
    assert isinstance(result, str)


def test_safe_json_nested() -> None:
    result = mod.safe_json({'a': {'b': [Path('/x')]}})
    assert isinstance(result['a']['b'][0], str)


def test_relative_to_root_inside(tmp_path: Path) -> None:
    child = tmp_path / 'sub' / 'file.txt'
    result = mod._relative_to_root(tmp_path, child)  # noqa: SLF001
    assert result == str(Path('sub') / 'file.txt')


def test_relative_to_root_outside(tmp_path: Path) -> None:
    other = Path('/completely/different')
    result = mod._relative_to_root(tmp_path, other)  # noqa: SLF001
    assert result == str(other)


def test_evidence_session_basic(tmp_path: Path) -> None:
    ev_dir = tmp_path / 'evidence'
    ev_dir.mkdir()
    session = mod.EvidenceSession(
        root=tmp_path,
        evidence_dir=ev_dir,
        log_name='test.log',
        command=['echo', 'hello'],
        metadata={'key': 'value'},
    )
    assert session.evidence_dir == ev_dir
    session.write('test message')
    session.close(status='ok', exit_code=0)
    # Manifest should exist
    manifest = ev_dir / 'manifest.json'
    assert manifest.exists()
    data = load_json_mapping_file(manifest)
    assert data['status'] == 'ok'


def test_evidence_session_emit_uses_public_output_and_log(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ev_dir = tmp_path / 'evidence'
    captured = {}

    monkeypatch.setattr(
        mod,
        'emit_line',
        lambda message, flush=False: captured.update(message=message, flush=flush),
    )

    session = mod.EvidenceSession(
        root=tmp_path,
        evidence_dir=ev_dir,
        log_name='test.log',
    )

    session.emit('hello')
    session.close(status='ok')

    assert captured == {'message': 'hello', 'flush': True}
    assert 'hello' in (ev_dir / 'test.log').read_text(encoding='utf-8')


def test_evidence_session_emits_subject_ids_in_agent_pulse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ev_dir = tmp_path / 'evidence'
    primary_root = tmp_path / 'primary'
    primary_root.mkdir(parents=True, exist_ok=True)
    governance_manifest, active_skill_manifest = _write_activation_manifests(tmp_path)
    recorded = {}

    def _record_pulse(**kwargs: object) -> object:
        recorded.update(kwargs)
        return tmp_path / 'pulse.json'

    monkeypatch.setattr(mod, 'emit_agent_pulse', _record_pulse)
    monkeypatch.setattr(mod, 'git_head_branch', lambda root: 'task/task-1')
    monkeypatch.setattr(mod, 'resolve_primary_checkout_root', lambda root: primary_root)
    monkeypatch.setattr(mod, 'primary_integration_branch', lambda: 'dev')
    monkeypatch.delenv('AGENT_PROVIDER', raising=False)
    monkeypatch.delenv('AGENT_MODEL', raising=False)
    monkeypatch.delenv('AGENT_CAPABILITIES', raising=False)
    monkeypatch.delenv(control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV, raising=False)
    monkeypatch.setenv(
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV,
        governance_manifest.as_posix(),
    )
    monkeypatch.setenv(
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
        active_skill_manifest.as_posix(),
    )

    session = mod.EvidenceSession(
        root=tmp_path,
        evidence_dir=ev_dir,
        log_name='test.log',
        metadata={
            'responsible_agent_id': 'agent-1',
            'governance_stage': 'proof',
            'subject_ids': ['repo.kernel'],
        },
    )

    session.close(status='ok')

    assert recorded == {
        'agent_id': 'agent-1',
        'stage': 'proof',
        'subject_ids': ['repo.kernel'],
        'metadata': {
            'active_skill_names': ['kernel-convergence'],
            'active_skill_manifest': active_skill_manifest.resolve().as_posix(),
            'activation_obligations': {
                'pre_reads': ['rules/agents/agents.md'],
                'during_rules': ['keep agents aligned'],
                'post_checks': ['pytest'],
                'broadcast_targets': ['build'],
                'closure_artifacts': ['validation evidence'],
            },
            'activation_skill_count': 1,
            'activation_unmatched_path_count': 0,
            'activation_pre_read_count': 1,
            'activation_during_rule_count': 1,
            'activation_post_check_count': 1,
            'activation_broadcast_target_count': 1,
            'activation_closure_artifact_count': 1,
            'activation_source': 'governance_facts_manifest',
            'active_subject_ids': ['repo.kernel'],
            'changed_scope_authority': control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY,
            'checkout_branch': 'task/task-1',
            'checkout_kind': 'linked',
            'checkout_root': tmp_path.resolve().as_posix(),
            'governance_facts_manifest': governance_manifest.resolve().as_posix(),
            'primary_expected_branch': 'dev',
            'primary_root': primary_root.resolve().as_posix(),
        },
        'root': tmp_path,
    }


def test_evidence_session_never_projects_retired_changed_manifest_into_pulse_metadata(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ev_dir = tmp_path / 'evidence'
    recorded = {}

    monkeypatch.setattr(
        mod,
        'emit_agent_pulse',
        lambda **kwargs: recorded.update(kwargs) or (tmp_path / 'pulse.json'),
    )
    monkeypatch.setattr(mod, 'git_head_branch', lambda root: 'task/task-1')
    monkeypatch.setattr(mod, 'resolve_primary_checkout_root', lambda root: tmp_path)
    monkeypatch.setattr(mod, 'primary_integration_branch', lambda: 'dev')
    monkeypatch.delenv(control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV, raising=False)
    monkeypatch.delenv(control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV, raising=False)
    monkeypatch.delenv(control_plane_env.ACTIVE_SKILL_MANIFEST_ENV, raising=False)
    monkeypatch.delenv(control_plane_env.ACTIVE_SKILL_NAMES_ENV, raising=False)

    session = mod.EvidenceSession(
        root=tmp_path,
        evidence_dir=ev_dir,
        log_name='test.log',
        metadata={
            'responsible_agent_id': 'agent-1',
            'governance_stage': 'proof',
        },
    )

    session.close(status='ok')

    assert 'metadata' in recorded
    assert 'changed_input_manifest' not in recorded['metadata']
    assert 'changed_scope_authority' not in recorded['metadata']


def test_evidence_session_none_dir(tmp_path: Path) -> None:
    session = mod.EvidenceSession(
        root=tmp_path,
        evidence_dir=None,
        log_name='test.log',
    )
    assert session.evidence_dir is None
    # write/close should not error
    session.write('ignored')
    session.close(status='skipped')


def test_evidence_session_from_args(tmp_path: Path) -> None:
    args = TestNamespace(evidence_dir=str(tmp_path / 'ev'), evidence_tag=None)
    session = mod.EvidenceSession.from_args(
        root=tmp_path,
        args=args,
        log_name='test.log',
    )
    assert session.evidence_dir == tmp_path / 'ev'
    session.close(status='ok')


def test_update_latest_index(tmp_path: Path) -> None:
    # Just verify it doesn't raise; path structure may vary
    mod.update_latest_index(tmp_path, 'my-check', {'result': 'pass'})


def test_build_latest_outcome_merges_extra_and_status() -> None:
    payload = mod.build_latest_outcome(
        7,
        extra={'name': 'demo', 'path': Path('var/evidence/demo')},
    )

    assert payload == {
        'name': 'demo',
        'path': 'var/evidence/demo',
        'status': 'failed',
        'exit_code': 7,
    }


def test_finalize_evidence_run_records_latest_and_closes() -> None:
    calls = {}

    class _EvidenceStub:
        def record_latest(self, name: str, *, extra: dict) -> None:
            calls['latest'] = {'name': name, 'extra': extra}

        def close(self, *, status: str, exit_code: int) -> None:
            calls['closed'] = {'status': status, 'exit_code': exit_code}

    mod.finalize_evidence_run(
        _EvidenceStub(),
        'demo',
        exit_code=3,
        extra={'kind': 'check'},
    )

    assert calls == {
        'latest': {
            'name': 'demo',
            'extra': {'kind': 'check', 'status': 'failed', 'exit_code': 3},
        },
        'closed': {'status': 'failed', 'exit_code': 3},
    }


def test_evidence_session_run_command_emits_heartbeat_for_silent_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ev_dir = tmp_path / 'evidence'
    session = mod.EvidenceSession(
        root=tmp_path,
        evidence_dir=ev_dir,
        log_name='test.log',
    )
    monkeypatch.setenv(mod.COMMAND_HEARTBEAT_SECONDS_ENV, '0.05')
    monkeypatch.setenv(mod.COMMAND_TIMEOUT_SECONDS_ENV, '0')

    code = session.run_command(
        [sys.executable, '-c', 'import time; time.sleep(0.2); print("done")'],
        cwd=tmp_path,
    )
    session.close(status='ok', exit_code=code)

    log_text = (ev_dir / 'test.log').read_text(encoding='utf-8')
    assert code == 0
    assert 'Command still running after' in log_text
    assert 'done' in log_text
