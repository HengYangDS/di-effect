"""Tests for stdlib text IO helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.io import text as text_io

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
