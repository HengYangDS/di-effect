"""Tests for docs/conf.py environment-driven runtime config."""

# ============================================================================
# Imports
# ============================================================================

import runpy
import sys
import types
from pathlib import Path

# ============================================================================
# Helpers
# ============================================================================


def _load_docs_conf(monkeypatch):
    sphinx_mod = types.ModuleType('sphinx')
    deprecation_mod = types.ModuleType('sphinx.deprecation')

    class _RemovedInSphinx80Warning(Warning):
        pass

    deprecation_mod.RemovedInSphinx80Warning = _RemovedInSphinx80Warning
    monkeypatch.setitem(sys.modules, 'sphinx', sphinx_mod)
    monkeypatch.setitem(sys.modules, 'sphinx.deprecation', deprecation_mod)
    path = Path(__file__).resolve().parents[3] / 'docs' / 'conf.py'
    return runpy.run_path(str(path))


# ============================================================================
# Tests
# ============================================================================


def test_docs_conf_resolves_repo_url_from_env(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_DOCS_REPO_URL', 'https://example.test/repo.git')
    monkeypatch.delenv('CI_PROJECT_URL', raising=False)
    monkeypatch.delenv('GITHUB_SERVER_URL', raising=False)
    monkeypatch.delenv('GITHUB_REPOSITORY', raising=False)
    monkeypatch.delenv('DI_EFFECT_DOCS_LINKCHECK_IGNORE', raising=False)

    config = _load_docs_conf(monkeypatch)

    assert config['_resolve_docs_repo_url']() == 'https://example.test/repo.git'
    assert config['html_theme_options']['footer_icons'][0]['url'] == 'https://example.test/repo.git'


def test_docs_conf_linkcheck_ignore_is_empty_by_default(monkeypatch):
    monkeypatch.delenv('DI_EFFECT_DOCS_REPO_URL', raising=False)
    monkeypatch.delenv('CI_PROJECT_URL', raising=False)
    monkeypatch.delenv('GITHUB_SERVER_URL', raising=False)
    monkeypatch.delenv('GITHUB_REPOSITORY', raising=False)
    monkeypatch.delenv('DI_EFFECT_DOCS_LINKCHECK_IGNORE', raising=False)

    config = _load_docs_conf(monkeypatch)

    assert config['linkcheck_ignore'] == []


def test_docs_conf_linkcheck_ignore_reads_env_patterns(monkeypatch):
    pattern_a = r'https://example.test/internal/.*'
    pattern_b = r'http://127\.0\.0\.1:8233/.*'
    monkeypatch.setenv(
        'DI_EFFECT_DOCS_LINKCHECK_IGNORE',
        '{0}{1}{2}{1}{0}'.format(pattern_a, config_os_pathsep(), pattern_b),
    )

    config = _load_docs_conf(monkeypatch)

    assert config['linkcheck_ignore'] == [pattern_a, pattern_b]


def config_os_pathsep():
    """Return the active OS path separator for env-list parsing."""
    return __import__('os').pathsep
