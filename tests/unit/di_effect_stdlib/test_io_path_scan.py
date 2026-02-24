"""Tests for path scan helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io import path_scan

# ============================================================================
# Tests
# ============================================================================


def test_iter_paths_by_suffix_root_scan(tmp_path):
    docs_dir = tmp_path / 'docs'
    docs_dir.mkdir()
    md_path = docs_dir / 'a.md'
    md_path.write_text('ok', encoding='utf-8')
    txt_path = docs_dir / 'b.txt'
    txt_path.write_text('ok', encoding='utf-8')

    skip_dir = tmp_path / 'var'
    skip_dir.mkdir()
    skip_path = skip_dir / 'skip.md'
    skip_path.write_text('no', encoding='utf-8')

    results = path_scan.iter_paths_by_suffix(
        tmp_path,
        suffixes=['.MD', 'txt'],
        skip_roots={'var'},
    )
    assert md_path in results
    assert txt_path in results
    assert skip_path not in results


def test_iter_paths_by_suffix_paths_expand(tmp_path):
    notes_dir = tmp_path / 'notes'
    notes_dir.mkdir()
    note_path = notes_dir / 'note.MD'
    note_path.write_text('ok', encoding='utf-8')

    results = path_scan.iter_paths_by_suffix(
        tmp_path,
        [Path('notes'), Path('notes/note.MD')],
        suffixes=['*.md'],
    )
    assert results == [note_path]


def test_iter_paths_by_suffix_filters_file(tmp_path):
    readme_path = tmp_path / 'readme.rst'
    readme_path.write_text('ok', encoding='utf-8')

    results = path_scan.iter_paths_by_suffix(
        tmp_path,
        [Path('readme.rst')],
        suffixes=['.md'],
    )
    assert results == []


def test_iter_paths_by_glob_matches_patterns(tmp_path):
    config_dir = tmp_path / 'config'
    config_dir.mkdir()
    env_path = config_dir / 'environment.yml'
    env_path.write_text('ok', encoding='utf-8')
    baseline_path = config_dir / 'lint-baseline.json'
    baseline_path.write_text('ok', encoding='utf-8')

    results = path_scan.iter_paths_by_glob(
        tmp_path,
        ['environment.yml', '*-baseline.json'],
    )
    assert env_path in results
    assert baseline_path in results


def test_iter_paths_by_glob_skip_parts(tmp_path):
    cache_dir = tmp_path / 'cache' / '__pycache__'
    cache_dir.mkdir(parents=True)
    cache_path = cache_dir / 'skip.py'
    cache_path.write_text('ok', encoding='utf-8')

    ok_path = tmp_path / 'ok.py'
    ok_path.write_text('ok', encoding='utf-8')

    results = path_scan.iter_paths_by_glob(
        tmp_path,
        ['*.py'],
        skip_parts={'__pycache__'},
    )
    assert ok_path in results
    assert cache_path not in results
