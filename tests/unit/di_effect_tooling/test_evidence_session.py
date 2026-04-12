"""Tests for evidence.session — helpers and EvidenceSession lifecycle."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.evidence.session as mod
from tests._json import load_json_document_file
from tests._json import load_json_mapping_file

# ============================================================================
# _utc_now
# ============================================================================


def test_utc_now_returns_string():
    result = mod._utc_now()  # noqa: SLF001
    assert isinstance(result, str)
    assert len(result) > 0


# ============================================================================
# _safe_json
# ============================================================================


def test_safe_json_primitives():
    assert mod._safe_json(None) is None  # noqa: SLF001
    assert mod._safe_json('hello') == 'hello'  # noqa: SLF001
    assert mod._safe_json(42) == 42  # noqa: SLF001
    assert mod._safe_json(3.14) == 3.14  # noqa: SLF001
    assert mod._safe_json(True) is True  # noqa: SLF001


def test_safe_json_mapping():
    result = mod._safe_json({'a': 1, 'b': [2, 3]})  # noqa: SLF001
    assert result == {'a': 1, 'b': [2, 3]}


def test_safe_json_iterable():
    result = mod._safe_json([1, 'two', None])  # noqa: SLF001
    assert result == [1, 'two', None]


def test_safe_json_non_serializable():
    result = mod._safe_json(Path('/tmp'))  # noqa: SLF001
    assert isinstance(result, str)


def test_safe_json_nested():
    result = mod._safe_json({'a': {'b': [Path('/x')]}})  # noqa: SLF001
    assert isinstance(result['a']['b'][0], str)


# ============================================================================
# _relative_to_root
# ============================================================================


def test_relative_to_root_inside(tmp_path):
    child = tmp_path / 'sub' / 'file.txt'
    result = mod._relative_to_root(tmp_path, child)  # noqa: SLF001
    assert result == str(Path('sub') / 'file.txt')


def test_relative_to_root_outside(tmp_path):
    other = Path('/completely/different')
    result = mod._relative_to_root(tmp_path, other)  # noqa: SLF001
    assert result == str(other)


# ============================================================================
# validate_evidence_options
# ============================================================================


def test_validate_evidence_options_both_raises():
    with pytest.raises(mod.typer.BadParameter):
        mod.validate_evidence_options(evidence_dir='/tmp/x', evidence_tag='tag')


def test_validate_evidence_options_neither_ok():
    mod.validate_evidence_options(evidence_dir=None, evidence_tag=None)


def test_validate_evidence_options_dir_only_ok():
    mod.validate_evidence_options(evidence_dir='/tmp/x', evidence_tag=None)


def test_validate_evidence_options_tag_only_ok():
    mod.validate_evidence_options(evidence_dir=None, evidence_tag='my-tag')


# ============================================================================
# resolve_evidence_dir
# ============================================================================


def test_resolve_evidence_dir_explicit(tmp_path):
    result = mod.resolve_evidence_dir(tmp_path, str(tmp_path / 'ev'), None)
    assert result == tmp_path / 'ev'


def test_resolve_evidence_dir_with_tag(tmp_path):
    result = mod.resolve_evidence_dir(tmp_path, None, 'my-tag')
    assert result is not None
    assert 'my-tag' in str(result)


def test_resolve_evidence_dir_none(tmp_path):
    result = mod.resolve_evidence_dir(tmp_path, None, None)
    # Returns None or a default path
    assert result is None or isinstance(result, Path)


# ============================================================================
# assumptions_path
# ============================================================================


def test_assumptions_path_with_dir(tmp_path):
    result = mod.assumptions_path(tmp_path)
    assert result.name == 'assumptions.json'
    assert result.parent == tmp_path


def test_assumptions_path_none():
    result = mod.assumptions_path(None)
    assert result is None


# ============================================================================
# load_assumptions
# ============================================================================


def test_load_assumptions_existing(tmp_path):
    path = tmp_path / 'assumptions.json'
    path.write_text('[]', encoding='utf-8')
    result = mod.load_assumptions(path)
    assert result == []


def test_load_assumptions_missing(tmp_path):
    result = mod.load_assumptions(tmp_path / 'nonexistent.json')
    assert result == []


# ============================================================================
# record_assumption
# ============================================================================


def test_record_assumption(tmp_path):
    mod.record_assumption(
        tmp_path,
        context='test context',
        decision='chose A',
        alternatives=['B', 'C'],
        reason='faster',
    )
    path = tmp_path / 'assumptions.json'
    assert path.exists()
    data = load_json_document_file(path)
    assert len(data) == 1
    assert data[0]['decision'] == 'chose A'
    assert isinstance(data[0].get('timestamp'), str)
    assert data[0]['id'].startswith(data[0]['timestamp'])


def test_record_assumption_none_dir():
    # Should silently do nothing
    mod.record_assumption(None, context='x', decision='y')


# ============================================================================
# EvidenceSession lifecycle
# ============================================================================


def test_evidence_session_basic(tmp_path):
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


def test_evidence_session_none_dir(tmp_path):
    session = mod.EvidenceSession(
        root=tmp_path,
        evidence_dir=None,
        log_name='test.log',
    )
    assert session.evidence_dir is None
    # write/close should not error
    session.write('ignored')
    session.close(status='skipped')


def test_evidence_session_from_args(tmp_path):
    args = SimpleNamespace(evidence_dir=str(tmp_path / 'ev'), evidence_tag=None)
    session = mod.EvidenceSession.from_args(
        root=tmp_path,
        args=args,
        log_name='test.log',
    )
    assert session.evidence_dir == tmp_path / 'ev'
    session.close(status='ok')


# ============================================================================
# update_latest_index
# ============================================================================


def test_update_latest_index(tmp_path):
    # Just verify it doesn't raise; path structure may vary
    mod.update_latest_index(tmp_path, 'my-check', {'result': 'pass'})


def test_evidence_session_run_command_emits_heartbeat_for_silent_command(tmp_path, monkeypatch):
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
