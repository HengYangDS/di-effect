"""Tests for mcp.servers.shared pure utility functions."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.mcp.servers.shared as mod

# ============================================================================
# RepoPaths
# ============================================================================


def test_repo_paths_attributes():
    rp = mod.RepoPaths(
        root=Path('/r'),
        docs_root=Path('/r/docs'),
        rules_root=Path('/r/rules'),
        runbook_registry=Path('/r/docs/guides/reference/runbook-registry.md'),
    )
    assert rp.root == Path('/r')
    assert rp.docs_root == Path('/r/docs')
    assert rp.ssot_root == Path('/r/docs')  # backward compat alias


# ============================================================================
# fastmcp
# ============================================================================


def test_fastmcp_returns_stub_without_library():
    app = mod.fastmcp('test-app')
    # Should return either real FastMCP or our stub
    assert hasattr(app, 'tool')
    assert hasattr(app, 'run')


def test_fastmcp_stub_tool_decorator():
    app = mod.fastmcp('test-app')

    @app.tool()
    def my_tool():
        return 'ok'

    assert callable(my_tool)
    assert my_tool() == 'ok'


# ============================================================================
# build_repo_paths
# ============================================================================


def test_build_repo_paths_returns_repo_paths():
    rp = mod.build_repo_paths()
    assert isinstance(rp, mod.RepoPaths)
    assert rp.root.exists()
    assert rp.docs_root.exists()


def test_build_repo_paths_uses_resolved_runbook_registry(monkeypatch, tmp_path):
    target = tmp_path / 'packages' / 'di-effect-tooling' / 'docs' / 'runbook-registry.md'
    monkeypatch.setattr(mod, 'resolve_runbook_registry', lambda root: target)  # noqa: SLF001

    rp = mod.build_repo_paths(tmp_path)

    assert rp.runbook_registry == target


# ============================================================================
# safe_join
# ============================================================================


def test_safe_join_normal(tmp_path):
    result = mod.safe_join(tmp_path, 'sub/file.txt')
    assert str(result).startswith(str(tmp_path))


def test_safe_join_escapes(tmp_path):
    with pytest.raises(ValueError, match='escapes'):
        mod.safe_join(tmp_path, '../../etc/passwd')


# ============================================================================
# read_text
# ============================================================================


def test_read_text(tmp_path):
    f = tmp_path / 'test.txt'
    f.write_text('hello world', encoding='utf-8')
    assert mod.read_text(f) == 'hello world'


# ============================================================================
# iter_markdown_files
# ============================================================================


def test_iter_markdown_files(tmp_path):
    (tmp_path / 'a.md').write_text('# A', encoding='utf-8')
    (tmp_path / 'b.txt').write_text('not md', encoding='utf-8')
    sub = tmp_path / 'sub'
    sub.mkdir()
    (sub / 'c.md').write_text('# C', encoding='utf-8')
    files = list(mod.iter_markdown_files(tmp_path))
    names = [f.name for f in files]
    assert 'a.md' in names
    assert 'c.md' in names
    assert 'b.txt' not in names


def test_iter_markdown_files_nonexistent(tmp_path):
    result = list(mod.iter_markdown_files(tmp_path / 'nope'))
    assert result == []


# ============================================================================
# to_lines
# ============================================================================


def test_to_lines():
    assert mod.to_lines('a\nb\nc') == ['a', 'b', 'c']


def test_to_lines_empty():
    assert mod.to_lines('') == []


# ============================================================================
# extract_snippet
# ============================================================================


def test_extract_snippet_normal():
    lines = ['L0', 'L1', 'L2', 'L3', 'L4']
    start, _end, snippet = mod.extract_snippet(lines, 2, 1)
    assert start == 2  # 1-based
    assert 'L1' in snippet
    assert 'L2' in snippet
    assert 'L3' in snippet


def test_extract_snippet_empty():
    assert mod.extract_snippet([], 0, 1) == (0, 0, '')


def test_extract_snippet_boundary():
    lines = ['only']
    start, _end, snippet = mod.extract_snippet(lines, 0, 5)
    assert start == 1
    assert snippet == 'only'


# ============================================================================
# tokenize
# ============================================================================


def test_tokenize():
    assert mod.tokenize('Hello World') == ['hello', 'world']


def test_tokenize_empty():
    assert mod.tokenize('') == []


def test_tokenize_extra_spaces():
    assert mod.tokenize('  a   b  ') == ['a', 'b']


# ============================================================================
# score_matches
# ============================================================================


def test_score_matches_phrase_hit():
    score, idx = mod.score_matches('hello world hello', ['hello'], 'hello')
    assert score > 0
    assert idx == 0


def test_score_matches_no_tokens():
    score, idx = mod.score_matches('text', [], '')
    assert score == 0
    assert idx == -1


def test_score_matches_token_only():
    score, idx = mod.score_matches('abc def', ['def'], '')
    assert score > 0
    assert idx >= 0


# ============================================================================
# line_index_from_offset
# ============================================================================


def test_line_index_from_offset():
    text = 'line0\nline1\nline2'
    assert mod.line_index_from_offset(text, 0) == 0
    assert mod.line_index_from_offset(text, 6) == 1
    assert mod.line_index_from_offset(text, 12) == 2


def test_line_index_from_offset_negative():
    assert mod.line_index_from_offset('text', -1) == 0


# ============================================================================
# json_loads_lines
# ============================================================================


def test_json_loads_lines_valid():
    payload = '{"a": 1}\n{"b": 2}\n'
    result = mod.json_loads_lines(payload)
    assert len(result) == 2
    assert result[0] == {'a': 1}


def test_json_loads_lines_invalid():
    payload = '{"ok": true}\nnot json\n'
    result = mod.json_loads_lines(payload)
    assert result[0] == {'ok': True}
    assert result[1] == {'raw': 'not json'}


def test_json_loads_lines_empty():
    assert mod.json_loads_lines('') == []
    assert mod.json_loads_lines('\n\n') == []


# ============================================================================
# ensure_env
# ============================================================================


def test_ensure_env_no_overrides():
    result = mod.ensure_env()
    assert 'PATH' in result or len(result) > 0


def test_ensure_env_with_overrides():
    result = mod.ensure_env({'MY_CUSTOM_VAR': 'test'})
    assert result['MY_CUSTOM_VAR'] == 'test'
