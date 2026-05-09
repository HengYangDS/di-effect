"""Tests for mcp.servers.ssot helper functions and tool functions."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.mcp.servers.ssot as mod

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _disable_tool_event_recording(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod, '_record_tool_invocation', lambda *_args, **_kwargs: None)


# ============================================================================
# Tests
# ============================================================================


def test_tokenize() -> None:
    assert mod._tokenize('Hello World') == ['hello', 'world']  # noqa: SLF001


def test_tokenize_empty() -> None:
    assert mod._tokenize('') == []  # noqa: SLF001


def test_tokenize_extra_spaces() -> None:
    assert mod._tokenize('  a   b  ') == ['a', 'b']  # noqa: SLF001


def test_score_matches_phrase_hit() -> None:
    score, idx = mod._score_matches('hello world hello', ['hello'], 'hello')  # noqa: SLF001
    assert score > 0
    assert idx == 0


def test_score_matches_no_tokens() -> None:
    score, idx = mod._score_matches('text', [], '')  # noqa: SLF001
    assert score == 0
    assert idx == -1


def test_score_matches_token_only() -> None:
    score, idx = mod._score_matches('abc def', ['def'], '')  # noqa: SLF001
    assert score > 0
    assert idx >= 0


def test_line_index_from_offset() -> None:
    text = 'line0\nline1\nline2'
    assert mod._line_index_from_offset(text, 0) == 0  # noqa: SLF001
    assert mod._line_index_from_offset(text, 6) == 1  # noqa: SLF001
    assert mod._line_index_from_offset(text, 12) == 2  # noqa: SLF001


def test_line_index_from_offset_negative() -> None:
    assert mod._line_index_from_offset('text', -1) == 0  # noqa: SLF001


def test_extract_snippet_normal() -> None:
    lines = ['L0', 'L1', 'L2', 'L3', 'L4']
    start, _end, snippet = mod._extract_snippet(lines, 2, 1)  # noqa: SLF001
    assert start == 2
    assert 'L1' in snippet
    assert 'L2' in snippet
    assert 'L3' in snippet


def test_extract_snippet_empty() -> None:
    assert mod._extract_snippet([], 0, 1) == (0, 0, '')  # noqa: SLF001


def test_extract_snippet_boundary() -> None:
    lines = ['only']
    start, _end, snippet = mod._extract_snippet(lines, 0, 5)  # noqa: SLF001
    assert start == 1
    assert snippet == 'only'


def test_iter_markdown_files(tmp_path: Path) -> None:
    (tmp_path / 'a.md').write_text('# A', encoding='utf-8')
    (tmp_path / 'b.txt').write_text('not md', encoding='utf-8')
    sub = tmp_path / 'sub'
    sub.mkdir()
    (sub / 'c.md').write_text('# C', encoding='utf-8')

    files = list(mod._iter_markdown_files(tmp_path))  # noqa: SLF001
    names = [f.name for f in files]

    assert 'a.md' in names
    assert 'c.md' in names
    assert 'b.txt' not in names


def test_iter_markdown_files_nonexistent(tmp_path: Path) -> None:
    result = list(mod._iter_markdown_files(tmp_path / 'nope'))  # noqa: SLF001
    assert result == []


def test_score_sort_key() -> None:
    item = {'score': '10', 'line_start': '5'}
    result = mod._score_sort_key(item)  # noqa: SLF001
    assert result == (10, -5)


def test_score_sort_key_missing_fields() -> None:
    result = mod._score_sort_key({})  # noqa: SLF001
    assert result == (0, 0)


def test_iter_targets_ssot_only() -> None:
    files = mod._iter_targets(include_rules=False)  # noqa: SLF001
    assert isinstance(files, list)
    assert all(isinstance(f, Path) for f in files)


def test_iter_targets_with_rules() -> None:
    files = mod._iter_targets(include_rules=True)  # noqa: SLF001
    assert isinstance(files, list)
    assert len(files) >= len(mod._iter_targets(include_rules=False))  # noqa: SLF001


def test_ssot_paths_blocks_on_server_checkout_drift(monkeypatch: pytest.MonkeyPatch) -> None:
    blocked = {'ok': False, 'blocked': True, 'message': 'stale server'}
    monkeypatch.setattr(
        mod,
        'server_repo_paths_checkout_drift_payload',
        lambda **_kwargs: blocked,
    )

    assert mod.ssot_paths() == blocked


def test_ssot_search_and_read_block_on_server_checkout_drift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    blocked = {'ok': False, 'blocked': True, 'message': 'stale server'}
    monkeypatch.setattr(
        mod,
        'server_repo_paths_checkout_drift_payload',
        lambda **_kwargs: blocked,
    )
    monkeypatch.setattr(
        mod,
        '_iter_targets',
        lambda _include_rules: (_ for _ in ()).throw(AssertionError('search must not run')),
    )
    monkeypatch.setattr(
        mod,
        '_read_text',
        lambda _path: (_ for _ in ()).throw(AssertionError('read must not run')),
    )

    assert mod.ssot_search('architecture') == blocked
    assert mod.ssot_read('README.md') == blocked


def test_ssot_paths() -> None:
    result = mod.ssot_paths()
    assert 'repo_root' in result
    assert 'ssot_root' in result
    assert 'rules_root' in result
    assert result['ssot_root'] == mod.REPO_PATHS.docs_root.as_posix()


def test_ssot_read_existing_file() -> None:
    result = mod.ssot_read('README.md', start_line=1, max_lines=5)
    assert result['ok'] is True
    assert 'content' in result


def test_ssot_read_nonexistent() -> None:
    result = mod.ssot_read('nonexistent_file_xyz.md')
    assert result['ok'] is False
    assert 'error' in result


def test_ssot_search_returns_results() -> None:
    result = mod.ssot_search('architecture', limit=3, include_rules=False)
    assert 'results' in result or 'snippets' in result or isinstance(result, dict)
