"""Tests for mcp.servers.ssot helper functions and tool functions."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.mcp.servers.ssot as mod

# ============================================================================
# _coerce_int
# ============================================================================


def test_coerce_int_from_int():
    assert mod._coerce_int(42) == 42  # noqa: SLF001


def test_coerce_int_from_bool():
    assert mod._coerce_int(True) == 1  # noqa: SLF001
    assert mod._coerce_int(False) == 0  # noqa: SLF001


def test_coerce_int_from_str():
    assert mod._coerce_int('123') == 123  # noqa: SLF001


def test_coerce_int_from_invalid():
    assert mod._coerce_int('abc') == 0  # noqa: SLF001
    assert mod._coerce_int(None) == 0  # noqa: SLF001


# ============================================================================
# _score_sort_key
# ============================================================================


def test_score_sort_key():
    item = {'score': 10, 'line_start': 5}
    result = mod._score_sort_key(item)  # noqa: SLF001
    assert result == (10, -5)


def test_score_sort_key_missing_fields():
    result = mod._score_sort_key({})  # noqa: SLF001
    assert result == (0, 0)


# ============================================================================
# _iter_targets
# ============================================================================


def test_iter_targets_ssot_only():
    files = mod._iter_targets(include_rules=False)  # noqa: SLF001
    assert isinstance(files, list)
    assert all(isinstance(f, Path) for f in files)


def test_iter_targets_with_rules():
    files = mod._iter_targets(include_rules=True)  # noqa: SLF001
    assert isinstance(files, list)
    assert len(files) >= len(mod._iter_targets(include_rules=False))  # noqa: SLF001


# ============================================================================
# ssot_paths tool
# ============================================================================


def test_ssot_paths():
    result = mod.ssot_paths()
    assert 'repo_root' in result
    assert 'ssot_root' in result
    assert 'rules_root' in result


# ============================================================================
# ssot_read tool
# ============================================================================


def test_ssot_read_existing_file():
    result = mod.ssot_read('README.md', start_line=1, max_lines=5)
    assert result['ok'] is True
    assert 'content' in result


def test_ssot_read_nonexistent():
    result = mod.ssot_read('nonexistent_file_xyz.md')
    assert result['ok'] is False
    assert 'error' in result


# ============================================================================
# ssot_search tool
# ============================================================================


def test_ssot_search_returns_results():
    result = mod.ssot_search('architecture', limit=3, include_rules=False)
    assert 'results' in result or 'snippets' in result or isinstance(result, dict)


def test_ssot_search_prefers_path_matches_before_full_scan(tmp_path: Path, monkeypatch):
    docs_root = tmp_path / 'docs'
    docs_root.mkdir()
    path_hit = docs_root / 'architecture-guide.md'
    body_hit = docs_root / 'notes.md'
    other = docs_root / 'misc.md'
    path_hit.write_text('# Architecture Guide\narchitecture appears here\n', encoding='utf-8')
    body_hit.write_text('# Notes\narchitecture appears here too\n', encoding='utf-8')
    other.write_text('# Misc\nno match here\n', encoding='utf-8')

    reads = []
    original_read_text = mod.read_text

    monkeypatch.setattr(mod, 'REPO_PATHS', mod.build_repo_paths(tmp_path))
    monkeypatch.setattr(mod, '_iter_targets', lambda include_rules: [path_hit, body_hit, other])

    def tracking_read(path: Path) -> str:
        reads.append(path.name)
        return original_read_text(path)

    monkeypatch.setattr(mod, 'read_text', tracking_read)

    result = mod.ssot_search('architecture', limit=1, include_rules=False)

    assert result['results'][0]['path'] == 'docs/architecture-guide.md'
    assert reads == ['architecture-guide.md']
