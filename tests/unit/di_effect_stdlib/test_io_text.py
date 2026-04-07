"""Tests for stdlib text IO helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_stdlib.io._windows_long_path as _windows_long_path
import di_effect_stdlib.io.text as text_io

# ============================================================================
# Tests
# ============================================================================


def test_read_text_and_write_text(tmp_path):
    path = tmp_path / 'note.txt'
    text_io.write_text(path, 'hello', ensure_parent=True)
    assert text_io.read_text(path) == 'hello'


def test_read_text_optional(tmp_path):
    missing = tmp_path / 'missing.txt'
    assert text_io.read_text_optional(missing, default='fallback') == 'fallback'


def test_write_text_creates_parent(tmp_path):
    nested = tmp_path / 'a' / 'b' / 'c.txt'
    text_io.write_text(nested, 'data', ensure_parent=True)
    assert nested.read_text(encoding='utf-8') == 'data'


def test_read_text_with_errors(tmp_path):
    path = tmp_path / 'bad.txt'
    path.write_bytes(b'\xff')
    assert text_io.read_text(path, errors='ignore') == ''


def test_read_text_optional_existing(tmp_path):
    path = tmp_path / 'optional.txt'
    path.write_bytes(b'\xff')
    assert text_io.read_text_optional(path, errors='ignore', default='fallback') == ''


def test_normalize_windows_long_path_skips_resolve_for_short_absolute_path(monkeypatch, tmp_path):
    path = (tmp_path / 'note.txt').resolve()
    calls = []

    def _unexpected_resolve(self, *args, **kwargs):
        calls.append(str(self))
        raise AssertionError('resolve should not be called for absolute short paths')

    monkeypatch.setattr(_windows_long_path.os, 'name', 'nt')
    monkeypatch.setattr(type(path), 'resolve', _unexpected_resolve)

    assert _windows_long_path.normalize_windows_long_path(path) == path
    assert calls == []
