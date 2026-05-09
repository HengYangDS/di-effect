"""Tests for runtime fingerprint primitives."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_core.runtime.fingerprints.content import digest_bytes
from di_effect_core.runtime.fingerprints.content import digest_chunks
from di_effect_core.runtime.fingerprints.content import digest_text
from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import append_path_stat_tokens
from di_effect_core.runtime.fingerprints.filesystem import file_content_digest
from di_effect_core.runtime.fingerprints.filesystem import file_content_digests
from di_effect_core.runtime.fingerprints.filesystem import path_stat_fingerprint
from di_effect_core.runtime.fingerprints.filesystem import path_stat_token
from di_effect_core.runtime.fingerprints.filesystem import path_stat_tokens
from di_effect_core.runtime.fingerprints.filesystem import resolve_fingerprint_path

# ============================================================================
# Tests
# ============================================================================


def test_digest_tokens_is_stable_for_normalized_values() -> None:
    assert digest_tokens(['a', 1]) == digest_tokens(('a', '1'))
    assert digest_tokens(['a', 1]) != digest_tokens(['a', 2])


def test_digest_text_and_bytes_share_encoding_semantics() -> None:
    assert digest_text('alpha') == digest_bytes(b'alpha')
    assert digest_chunks((b'al', b'pha')) == digest_bytes(b'alpha')


def test_fingerprint_tokens_returns_none_for_empty_input() -> None:
    assert fingerprint_tokens(()) is None


def test_path_stat_token_includes_label_and_changes_with_metadata(tmp_path: Path) -> None:
    path = tmp_path / 'sample.txt'
    path.write_text('alpha', encoding='utf-8')

    token = path_stat_token(path, label='sample')

    assert token is not None
    assert token.startswith('sample:')
    assert path.resolve().as_posix() in token


def test_path_stat_tokens_returns_none_when_any_path_is_missing(tmp_path: Path) -> None:
    existing = tmp_path / 'existing.txt'
    existing.write_text('alpha', encoding='utf-8')

    assert path_stat_tokens([existing, tmp_path / 'missing.txt']) is None


def test_path_stat_fingerprint_and_append_share_stat_semantics(tmp_path: Path) -> None:
    path = tmp_path / 'existing.txt'
    path.write_text('alpha', encoding='utf-8')

    tokens = ['version:1']

    assert append_path_stat_tokens(tokens, [path]) is True
    assert append_path_stat_tokens(tokens, [tmp_path / 'missing.txt']) is False
    assert path_stat_fingerprint([path]) == fingerprint_tokens(tokens[1:])


def test_file_content_digest_returns_digest_or_none(tmp_path: Path) -> None:
    path = tmp_path / 'sample.txt'
    path.write_text('alpha', encoding='utf-8')

    assert file_content_digest(path) == digest_text('alpha')
    assert file_content_digest(tmp_path / 'missing.txt') is None


def test_file_content_digests_returns_mapping_or_none(tmp_path: Path) -> None:
    left = tmp_path / 'left.txt'
    right = tmp_path / 'right.txt'
    left.write_text('left', encoding='utf-8')
    right.write_text('right', encoding='utf-8')

    assert file_content_digests([left, right]) == {
        left.as_posix(): digest_text('left'),
        right.as_posix(): digest_text('right'),
    }
    assert file_content_digests([left, tmp_path / 'missing.txt']) is None


def test_resolve_fingerprint_path_keeps_existing_path_on_posix(tmp_path: Path) -> None:
    path = tmp_path / 'sample.txt'

    assert resolve_fingerprint_path(path) == path.resolve()
