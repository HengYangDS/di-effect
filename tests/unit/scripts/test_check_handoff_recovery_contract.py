"""Tests for scripts.checks.check_handoff_recovery_contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.output as output_module
from scripts.checks import check_handoff_recovery_contract as module

# ============================================================================
# Helpers
# ============================================================================


def _valid_payload() -> dict:
    """Return a minimal valid contract payload."""
    return {
        'schema_version': 2,
        'generated_at_utc': '2026-03-21T00:00:00Z',
        'batch': {
            'id': '2026-03-07',
            'handoff_root': 'var/reports/agent_session_handoffs',
            'path': 'var/reports/agent_session_handoffs/2026-03-07',
        },
        'required_files': [
            {'path': 'x', 'exists': True, 'size_bytes': 1, 'sha256': 'abc'},
        ],
        'manifest': {
            'path': 'var/reports/agent_session_handoffs/2026-03-07/manifest.json',
            'session_count': 4,
            'status_counts': {'no_failure_seen_in_logs': 2},
            'tier_counts': {'A': 2, 'B': 1, 'C': 1, 'unknown': 0},
            'invalid_entries': [],
            'all_entries_resolve': True,
        },
        'sessions': {
            'directory': 'var/reports/agent_session_handoffs/2026-03-07/sessions',
            'file_count': 4,
            'matches_manifest_count': True,
        },
        'documents': {
            'context_synthesis': {
                'path': 'var/reports/agent_session_handoffs/2026-03-07/CONTEXT_SYNTHESIS.md',
                'required_sections': {},
                'all_sections_present': True,
            },
            'session_intent_abstraction': {
                'path': 'var/reports/agent_session_handoffs/2026-03-07/SESSION_INTENT_ABSTRACTION.md',
                'has_table_header': True,
                'tier_counts': {'A': 2, 'B': 1, 'C': 1},
            },
            'session_intent_matrix': {
                'path': 'var/reports/agent_session_handoffs/2026-03-07/SESSION_INTENT_MATRIX.md',
                'has_table_header': True,
                'tier_counts': {'A': 2, 'B': 1, 'C': 1},
            },
        },
        'integrity': {
            'all_required_files_present': True,
            'status_values_valid': True,
            'manifest_entries_resolve': True,
            'manifest_matches_session_file_count': True,
            'tier_counts_consistent': True,
        },
        'evidence_refs': [
            'CONTEXT_SYNTHESIS.md',
            'SESSION_INTENT_ABSTRACTION.md',
            'SESSION_INTENT_MATRIX.md',
            'manifest.json',
            'sessions/01__session.md',
        ],
        'next_steps': [
            'Review evidence bundle and use the latest handoff batch for resume/recovery.'
        ],
    }


def _seed_batch_files(root: Path, *, batch_id: str) -> None:
    """Create minimal batch files required by the contract tests."""
    batch = root / 'var' / 'reports' / 'agent_session_handoffs' / batch_id
    sessions = batch / 'sessions'
    sessions.mkdir(parents=True, exist_ok=True)
    for name in (
        'CONTEXT_SYNTHESIS.md',
        'SESSION_INTENT_ABSTRACTION.md',
        'SESSION_INTENT_MATRIX.md',
        'manifest.json',
    ):
        (batch / name).write_text('# seeded\n', encoding='utf-8')
    (sessions / '01__session.md').write_text('# session 1\n', encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_accepts_valid_payload(tmp_path: Path):
    handoff_root = tmp_path / 'var' / 'reports' / 'agent_session_handoffs'
    (handoff_root / '2026-03-06').mkdir(parents=True, exist_ok=True)
    _seed_batch_files(tmp_path, batch_id='2026-03-07')
    payload = _valid_payload()
    issues = module._collect_issues(payload, root=tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_reports_integrity_and_latest_batch_violations(tmp_path: Path):
    _seed_batch_files(tmp_path, batch_id='2026-03-06')
    _seed_batch_files(tmp_path, batch_id='2026-03-07')
    payload = _valid_payload()
    payload['batch']['id'] = '2026-03-06'
    payload['batch']['path'] = 'var/reports/agent_session_handoffs/2026-03-06'
    payload['integrity']['tier_counts_consistent'] = False
    issues = module._collect_issues(payload, root=tmp_path)  # noqa: SLF001
    assert any('tier_counts_consistent' in issue for issue in issues)
    assert any('batch id is not latest' in issue for issue in issues)


def test_collect_issues_reports_invalid_actionability_fields(tmp_path: Path):
    _seed_batch_files(tmp_path, batch_id='2026-03-07')
    payload = _valid_payload()
    payload['evidence_refs'] = ['manifest.json', 'manifest.json', '../outside.md']
    payload['next_steps'] = []

    issues = module._collect_issues(payload, root=tmp_path)  # noqa: SLF001

    assert any('field "evidence_refs"' in issue for issue in issues)
    assert any('field "next_steps" must not be empty.' in issue for issue in issues)


def test_collect_issues_accepts_empty_payload_when_no_batches_exist(tmp_path: Path):
    payload = _valid_payload()
    payload['batch']['id'] = ''
    payload['batch']['path'] = ''
    payload['required_files'] = []
    payload['manifest']['path'] = ''
    payload['manifest']['session_count'] = 0
    payload['manifest']['status_counts'] = {}
    payload['manifest']['tier_counts'] = {'A': 0, 'B': 0, 'C': 0, 'unknown': 0}
    payload['sessions']['directory'] = ''
    payload['sessions']['file_count'] = 0
    payload['documents']['context_synthesis']['path'] = ''
    payload['documents']['session_intent_abstraction']['path'] = ''
    payload['documents']['session_intent_abstraction']['tier_counts'] = {
        'A': 0,
        'B': 0,
        'C': 0,
    }
    payload['documents']['session_intent_matrix']['path'] = ''
    payload['documents']['session_intent_matrix']['tier_counts'] = {'A': 0, 'B': 0, 'C': 0}
    payload['evidence_refs'] = []
    payload['next_steps'] = [
        'Generate a handoff batch under var/reports/agent_session_handoffs before relying on the recovery contract.'
    ]

    issues = module._collect_issues(payload, root=tmp_path)  # noqa: SLF001

    assert issues == []


def test_main_emits_missing_contract_report(monkeypatch, tmp_path: Path, capsys):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    _seed_batch_files(tmp_path, batch_id='2026-03-07')

    exit_code = module.main()
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Handoff Recovery Contract' in output
    assert 'Summary' in output
    assert 'Status' in output
    assert 'failed' in output
    assert 'Path' in output
    assert module.CONTRACT_PATH.as_posix() in output
    assert 'Issue' in output
    assert 'Contract JSON missing or invalid.' in output
    assert 'Hint' in output
    assert 'generate_handoff_recovery_contract' in output


def test_main_allows_missing_contract_when_no_batches_exist(monkeypatch, tmp_path: Path):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = []

    def _capture_success(message: str) -> None:
        messages.append(message)

    monkeypatch.setattr(module, 'emit_check_success', _capture_success)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Handoff recovery contract']
