"""Tests for scripts.maintenance.generate_handoff_recovery_contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import generate_handoff_recovery_contract as module
from tests._json import load_json_document_file
from tests._json import load_json_mapping_file
from tests._json import write_json_document_file

# ============================================================================
# Helpers
# ============================================================================


def _seed_batch(root: Path, *, batch_id: str = '2026-03-07') -> Path:
    """Create one synthetic handoff batch for contract tests."""
    batch = root / 'var' / 'reports' / 'agent_session_handoffs' / batch_id
    sessions_dir = batch / 'sessions'
    sessions_dir.mkdir(parents=True, exist_ok=True)

    for index in range(1, 5):
        (sessions_dir / '{0:02d}__session.md'.format(index)).write_text(
            '# session {0}\n'.format(index),
            encoding='utf-8',
        )

    manifest = [
        {
            'chat_id': 'chat-1',
            'status': 'no_failure_seen_in_logs',
            'file': str((sessions_dir / '01__session.md').resolve()),
            'user_message_count': 5,
        },
        {
            'chat_id': 'chat-2',
            'status': 'resume_failed_no_rollout',
            'file': str((sessions_dir / '02__session.md').resolve()),
            'user_message_count': 3,
        },
        {
            'chat_id': 'chat-3',
            'status': 'error_seen_but_session_not_in_workspace',
            'file': str((sessions_dir / '03__session.md').resolve()),
            'user_message_count': 1,
        },
        {
            'chat_id': 'chat-4',
            'status': 'error_seen_but_session_not_in_workspace',
            'file': str((sessions_dir / '04__session.md').resolve()),
            'user_message_count': 0,
        },
    ]
    write_json_document_file(batch / 'manifest.json', manifest, ensure_ascii=True)
    (batch / 'index.md').write_text('# index\n', encoding='utf-8')
    (batch / 'CONTEXT_SYNTHESIS.md').write_text(
        '\n'.join(
            [
                '# Context',
                '## 2. Evidence Confidence',
                '### 2.1 Reconstruction Tiers',
                '## 10. Follow-up Plan (Actionable)',
                '',
            ]
        ),
        encoding='utf-8',
    )
    (batch / 'SESSION_INTENT_ABSTRACTION.md').write_text(
        '\n'.join(
            [
                '# Abstraction',
                module.REQUIRED_ABSTRACTION_HEADER,
                '|---:|---|---|---|---|---|',
                '| 1 | s1 | A-foo | c | l | e |',
                '| 2 | s2 | A-bar | c | l | e |',
                '| 3 | s3 | B-baz | c | l | e |',
                '| 4 | s4 | C-qux | c | l | e |',
                '',
            ]
        ),
        encoding='utf-8',
    )
    (batch / 'SESSION_INTENT_MATRIX.md').write_text(
        '\n'.join(
            [
                '# Matrix',
                module.REQUIRED_MATRIX_HEADER,
                '|---:|---|---|---|---|---:|---|---|',
                '| 1 | s1 | c1 | ok | A-foo | 1 | i | m |',
                '| 2 | s2 | c2 | ok | A-bar | 1 | i | m |',
                '| 3 | s3 | c3 | err | B-baz | 1 | i | m |',
                '| 4 | s4 | c4 | err | C-qux | 0 | i | m |',
                '',
            ]
        ),
        encoding='utf-8',
    )
    return batch


# ============================================================================
# Tests
# ============================================================================


def test_resolve_batch_dir_returns_latest(tmp_path: Path):
    root = tmp_path
    handoff_root = root / 'var' / 'reports' / 'agent_session_handoffs'
    _seed_batch(root, batch_id='2026-03-06')
    newest = _seed_batch(root, batch_id='2026-03-07')
    resolved = module._resolve_batch_dir(  # noqa: SLF001
        root=root,
        handoff_root=handoff_root,
        batch_id='',
    )
    assert resolved == newest


def test_batch_contract_builds_consistent_tier_counts(tmp_path: Path):
    batch = _seed_batch(tmp_path)
    payload = module._batch_contract(  # noqa: SLF001
        root=tmp_path,
        handoff_root=tmp_path / 'var' / 'reports' / 'agent_session_handoffs',
        batch_dir=batch,
    )
    integrity = payload['integrity']
    manifest = payload['manifest']

    assert isinstance(integrity, dict)
    assert isinstance(manifest, dict)
    assert payload['schema_version'] == 2
    assert integrity['all_required_files_present'] is True
    assert integrity['status_values_valid'] is True
    assert integrity['manifest_entries_resolve'] is True
    assert integrity['manifest_matches_session_file_count'] is True
    assert integrity['tier_counts_consistent'] is True
    assert manifest['session_count'] == 4
    assert manifest['tier_counts'] == {'A': 2, 'B': 1, 'C': 1, 'unknown': 0}
    assert payload['evidence_refs'] == [
        'CONTEXT_SYNTHESIS.md',
        'SESSION_INTENT_ABSTRACTION.md',
        'SESSION_INTENT_MATRIX.md',
        'index.md',
        'manifest.json',
        'sessions/01__session.md',
        'sessions/02__session.md',
        'sessions/03__session.md',
        'sessions/04__session.md',
    ]
    assert payload['next_steps'] == [
        'Review evidence bundle and use the latest handoff batch for resume/recovery.'
    ]


def test_batch_contract_next_steps_capture_remediation_guidance(tmp_path: Path):
    older = _seed_batch(tmp_path, batch_id='2026-03-06')
    _seed_batch(tmp_path, batch_id='2026-03-07')
    (older / 'CONTEXT_SYNTHESIS.md').write_text('# Context\n', encoding='utf-8')
    manifest = load_json_document_file(older / 'manifest.json')
    manifest[0]['status'] = 'unexpected'
    write_json_document_file(older / 'manifest.json', manifest, ensure_ascii=True)

    payload = module._batch_contract(  # noqa: SLF001
        root=tmp_path,
        handoff_root=tmp_path / 'var' / 'reports' / 'agent_session_handoffs',
        batch_dir=older,
    )

    assert any('Repair 1 invalid manifest entry' in step for step in payload['next_steps'])
    assert any(
        'Complete required context synthesis sections' in step for step in payload['next_steps']
    )
    assert any('latest handoff batch: 2026-03-07' in step for step in payload['next_steps'])


def test_manifest_invalid_entries_reports_bad_status(tmp_path: Path):
    batch = _seed_batch(tmp_path)
    entries = module._load_manifest(batch / 'manifest.json')  # noqa: SLF001
    entries[0]['status'] = 'unexpected'
    issues = module._manifest_invalid_entries(  # noqa: SLF001
        entries,
        root=tmp_path,
        handoff_root=tmp_path / 'var' / 'reports' / 'agent_session_handoffs',
    )
    assert any('invalid status' in issue for issue in issues)


def test_run_writes_empty_contract_when_no_batches_exist(tmp_path: Path, monkeypatch) -> None:
    output = tmp_path / 'var' / 'artifacts' / 'handoffs' / 'recovery_contract.json'
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            handoff_root=Path('var/reports/agent_session_handoffs'),
            batch_id='',
            output=output,
        )
    )

    payload = load_json_mapping_file(output)
    assert exit_code == 0
    assert payload['schema_version'] == 2
    assert payload['batch']['id'] == ''
    assert payload['required_files'] == []
    assert payload['manifest']['session_count'] == 0
    assert payload['evidence_refs'] == []
    assert payload['next_steps'] == [
        'Generate a handoff batch under var/reports/agent_session_handoffs before relying on the recovery contract.'
    ]


def test_run_resolves_relative_output_from_repo_root(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            handoff_root=Path('var/reports/agent_session_handoffs'),
            batch_id='',
            output=Path('var/artifacts/handoffs/recovery_contract.json'),
        )
    )

    assert exit_code == 0
    assert (tmp_path / 'var' / 'artifacts' / 'handoffs' / 'recovery_contract.json').is_file()
