"""Tests for doctor scaffold helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_cli.doctor import scaffold

# ============================================================================
# Tests
# ============================================================================


def test_dist_slug_normalizes_and_rejects_empty():
    assert scaffold._dist_slug('My Plugin') == 'my-plugin'
    with pytest.raises(ValueError):
        scaffold._dist_slug('!!!')


def test_package_slug_normalizes_and_prefixes_digits():
    assert scaffold._package_slug('My Plugin') == 'my_plugin'
    assert scaffold._package_slug('123') == 'plugin_123'
    with pytest.raises(ValueError):
        scaffold._package_slug('---')


def test_scaffold_plugin_dry_run(tmp_path):
    plugin_dir = tmp_path / 'demo'
    created = scaffold._scaffold_plugin(plugin_dir, 'demo_plugin', dry_run=True)
    assert plugin_dir.exists() is False
    assert (plugin_dir / 'pyproject.toml') in created
    assert (plugin_dir / 'README.md') in created
    assert (plugin_dir / 'src' / 'demo_plugin' / '__init__.py') in created
    assert (plugin_dir / 'src' / 'demo_plugin' / 'cli.py') in created


def test_scaffold_plugin_creates_files(tmp_path):
    plugin_dir = tmp_path / 'demo'
    created = scaffold._scaffold_plugin(plugin_dir, 'demo_plugin', force=True, dry_run=False)
    for path in created:
        assert path.exists()
    readme = (plugin_dir / 'README.md').read_text(encoding='utf-8')
    assert 'di-effect CLI Plugin Scaffold' in readme
    pyproject = (plugin_dir / 'pyproject.toml').read_text(encoding='utf-8')
    assert 'di-effect-cli-plugin-demo-plugin' in pyproject


def test_scaffold_plugin_rejects_reserved_name(tmp_path):
    with pytest.raises(ValueError, match='reserved'):
        scaffold._scaffold_plugin(tmp_path / 'plugin', 'doctor', dry_run=True)


def test_scaffold_plugin_rejects_invalid_name(tmp_path):
    with pytest.raises(ValueError, match='alphanumeric'):
        scaffold._scaffold_plugin(tmp_path / 'plugin', 'bad name!', dry_run=True)


def test_scaffold_plugin_rejects_existing_file(tmp_path):
    plugin_path = tmp_path / 'plugin'
    plugin_path.write_text('x', encoding='utf-8')
    with pytest.raises(ValueError, match='file'):
        scaffold._scaffold_plugin(plugin_path, 'demo', dry_run=True)


def test_scaffold_plugin_rejects_existing_dir_without_force(tmp_path):
    plugin_path = tmp_path / 'plugin'
    plugin_path.mkdir()
    with pytest.raises(ValueError, match='already exists'):
        scaffold._scaffold_plugin(plugin_path, 'demo', dry_run=True)


def test_scaffold_plugin_existing_dir_with_force(tmp_path):
    plugin_path = tmp_path / 'plugin'
    plugin_path.mkdir()
    created = scaffold._scaffold_plugin(plugin_path, 'demo', force=True, dry_run=True)
    assert (plugin_path / 'pyproject.toml') in created


def test_find_repo_root(tmp_path):
    root = tmp_path / 'repo'
    scripts_dir = root / 'scripts' / 'generate'
    scripts_dir.mkdir(parents=True)
    sentinel = scripts_dir / 'generate_completions.py'
    sentinel.write_text('# ok', encoding='utf-8')

    nested = root / 'child' / 'deep'
    nested.mkdir(parents=True)
    assert scaffold._find_repo_root(nested) == root
    assert scaffold._find_repo_root(tmp_path / 'missing') is None
