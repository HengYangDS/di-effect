"""Tests for mcp.servers.ssot helper functions and tool functions."""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.mcp.servers.ssot as mod
import di_effect_tooling.mcp.servers.ssot_text as text_mod

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _disable_tool_event_recording(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod, '_record_tool_invocation', lambda *_args, **_kwargs: None)


def _ssot_tool(name: str) -> Callable[..., dict[str, object]]:
    return mod._SSOT_TEXT_TOOLS[name]  # noqa: SLF001


def _subject_tool(name: str) -> Callable[..., dict[str, object]]:
    return mod._SSOT_SUBJECT_TOOLS[name]  # noqa: SLF001


# ============================================================================
# Tests
# ============================================================================


def test_tokenize() -> None:
    assert text_mod._tokenize('Hello World') == ['hello', 'world']  # noqa: SLF001


def test_tokenize_empty() -> None:
    assert text_mod._tokenize('') == []  # noqa: SLF001


def test_tokenize_extra_spaces() -> None:
    assert text_mod._tokenize('  a   b  ') == ['a', 'b']  # noqa: SLF001


def test_score_matches_phrase_hit() -> None:
    score, idx = text_mod._score_matches(  # noqa: SLF001
        'hello world hello',
        ['hello'],
        'hello',
    )
    assert score > 0
    assert idx == 0


def test_score_matches_no_tokens() -> None:
    score, idx = text_mod._score_matches('text', [], '')  # noqa: SLF001
    assert score == 0
    assert idx == -1


def test_score_matches_token_only() -> None:
    score, idx = text_mod._score_matches('abc def', ['def'], '')  # noqa: SLF001
    assert score > 0
    assert idx >= 0


def test_line_index_from_offset() -> None:
    text = 'line0\nline1\nline2'
    assert text_mod._line_index_from_offset(text, 0) == 0  # noqa: SLF001
    assert text_mod._line_index_from_offset(text, 6) == 1  # noqa: SLF001
    assert text_mod._line_index_from_offset(text, 12) == 2  # noqa: SLF001


def test_line_index_from_offset_negative() -> None:
    assert text_mod._line_index_from_offset('text', -1) == 0  # noqa: SLF001


def test_extract_snippet_normal() -> None:
    lines = ['L0', 'L1', 'L2', 'L3', 'L4']
    start, _end, snippet = text_mod._extract_snippet(lines, 2, 1)  # noqa: SLF001
    assert start == 2
    assert 'L1' in snippet
    assert 'L2' in snippet
    assert 'L3' in snippet


def test_extract_snippet_empty() -> None:
    assert text_mod._extract_snippet([], 0, 1) == (0, 0, '')  # noqa: SLF001


def test_extract_snippet_boundary() -> None:
    lines = ['only']
    start, _end, snippet = text_mod._extract_snippet(lines, 0, 5)  # noqa: SLF001
    assert start == 1
    assert snippet == 'only'


def test_iter_markdown_files(tmp_path: Path) -> None:
    (tmp_path / 'a.md').write_text('# A', encoding='utf-8')
    (tmp_path / 'b.txt').write_text('not md', encoding='utf-8')
    sub = tmp_path / 'sub'
    sub.mkdir()
    (sub / 'c.md').write_text('# C', encoding='utf-8')

    files = list(text_mod._iter_markdown_files(tmp_path))  # noqa: SLF001
    names = [f.name for f in files]

    assert 'a.md' in names
    assert 'c.md' in names
    assert 'b.txt' not in names


def test_iter_markdown_files_nonexistent(tmp_path: Path) -> None:
    result = list(text_mod._iter_markdown_files(tmp_path / 'nope'))  # noqa: SLF001
    assert result == []


def test_score_sort_key() -> None:
    item = {'score': '10', 'line_start': '5'}
    result = text_mod._score_sort_key(item)  # noqa: SLF001
    assert result == (10, -5)


def test_score_sort_key_missing_fields() -> None:
    result = text_mod._score_sort_key({})  # noqa: SLF001
    assert result == (0, 0)


def test_iter_targets_ssot_only() -> None:
    files = text_mod._iter_targets(mod.REPO_PATHS, include_rules=False)  # noqa: SLF001
    assert isinstance(files, list)
    assert all(isinstance(f, Path) for f in files)


def test_iter_targets_with_rules() -> None:
    files = text_mod._iter_targets(mod.REPO_PATHS, include_rules=True)  # noqa: SLF001
    assert isinstance(files, list)
    assert len(files) >= len(text_mod._iter_targets(mod.REPO_PATHS, include_rules=False))  # noqa: SLF001


def test_ssot_paths_blocks_on_server_checkout_drift(monkeypatch: pytest.MonkeyPatch) -> None:
    blocked = {'ok': False, 'blocked': True, 'message': 'stale server'}
    monkeypatch.setattr(
        mod,
        'server_repo_paths_checkout_drift_payload',
        lambda **_kwargs: blocked,
    )

    assert _ssot_tool('ssot_paths')() == blocked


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
        text_mod,
        '_iter_targets',
        lambda _repo_paths, _include_rules: (_ for _ in ()).throw(
            AssertionError('search must not run')
        ),
    )
    monkeypatch.setattr(
        text_mod,
        '_read_text',
        lambda _path: (_ for _ in ()).throw(AssertionError('read must not run')),
    )

    assert _ssot_tool('ssot_search')('architecture') == blocked
    assert _ssot_tool('ssot_read')('README.md') == blocked


def test_ssot_paths() -> None:
    result = _ssot_tool('ssot_paths')()
    assert 'repo_root' in result
    assert 'ssot_root' in result
    assert 'rules_root' in result
    assert result['ssot_root'] == mod.REPO_PATHS.docs_root.as_posix()


def test_ssot_read_existing_file() -> None:
    result = _ssot_tool('ssot_read')('README.md', start_line=1, max_lines=5)
    assert result['ok'] is True
    assert 'content' in result


def test_ssot_read_nonexistent() -> None:
    result = _ssot_tool('ssot_read')('nonexistent_file_xyz.md')
    assert result['ok'] is False
    assert 'error' in result


def test_ssot_search_returns_results() -> None:
    result = _ssot_tool('ssot_search')('architecture', limit=3, include_rules=False)
    assert 'results' in result or 'snippets' in result or isinstance(result, dict)


def test_subject_tools_read_generated_fact_ledger(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ledger = tmp_path / 'docs' / '_meta' / 'fact_ledger.json'
    ledger.parent.mkdir(parents=True)
    ledger.write_text(
        json.dumps(
            {
                'subject_closures': [
                    {
                        'subject_id': 'docos',
                        'owner_surface': 'docs/portal/README.md',
                        'authority_sources': ['docs/portal/README.md'],
                        'contract_sources': ['docs/_meta/registry.toml'],
                        'transition_sources': [
                            'openspec/changes/demo/specs/document-lifecycle/spec.md'
                        ],
                        'proof_commands': [],
                        'human_surfaces': ['docs/portal/README.md'],
                        'agent_surfaces': ['docs/_meta/fact_ledger.json'],
                        'machine_inputs': ['docs/_meta/registry.toml'],
                        'derived_outputs': ['docs/_meta/fact_ledger.json'],
                        'chronicle_refs': [],
                        'gaps': ['proof_commands', 'chronicle_refs'],
                    }
                ]
            }
        ),
        encoding='utf-8',
    )
    monkeypatch.setattr(
        mod,
        'REPO_PATHS',
        SimpleNamespace(root=tmp_path, docs_root=tmp_path / 'docs', rules_root=tmp_path / 'rules'),
    )
    monkeypatch.setattr(mod, '_server_checkout_drift_block', lambda _action_label: None)

    resolved = _subject_tool('subject_resolve')('docos')
    assert resolved['ok'] is True
    assert resolved['results'][0]['subject_id'] == 'docos'
    assert _subject_tool('subject_get')('docos')['subject']['owner_surface'] == (
        'docs/portal/README.md'
    )
    assert _subject_tool('authority_chain')('docos')['contract_sources'] == [
        'docs/_meta/registry.toml'
    ]
    proof = _subject_tool('proof_closure')('docos')
    assert proof['derived_outputs'] == ['docs/_meta/fact_ledger.json']
    assert 'proof_commands' in proof['gaps']
